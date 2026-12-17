#!/usr/bin/env python3
"""Build visibility-aware, fail-closed standing-capsule clearance evidence from Redwood RGB-D.

Only measured depth rays establish observed-free voxels. Unseen voxels remain unknown;
FARO geometry supplies the metric room frame and navigation candidate, not free-space.
"""
from __future__ import annotations
import argparse, hashlib, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
from redwood_rgbd_to_erp import camera_to_world, frame_id, read_trajectory
from validate_redwood_aligned_faro import aligned_frame_transform


def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(8*1024*1024),b""): h.update(chunk)
    return h.hexdigest()


def mark_ray_evidence(free: np.ndarray, occupied: np.ndarray, origin: np.ndarray,
                      endpoints: np.ndarray, voxel_origin: np.ndarray,
                      voxel_size: float, max_range: float) -> None:
    """Rasterize measured rays; no-return regions are never marked free."""
    if endpoints.ndim != 2 or endpoints.shape[1] != 3:
        raise ValueError("endpoints must be Nx3")
    if not np.isfinite(origin).all() or not np.isfinite(endpoints).all():
        raise ValueError("ray geometry must be finite")
    ny,nz,nx=free.shape
    delta=endpoints-origin[None,:]
    ranges=np.linalg.norm(delta,axis=1)
    valid=(ranges>0.15)&(ranges<=max_range)
    delta=delta[valid]; ranges=ranges[valid]; ends=endpoints[valid]
    if not len(ranges): return
    directions=delta/ranges[:,None]
    step=max(voxel_size*0.5,0.025)
    steps=int(math.ceil(float(ranges.max())/step))
    for k in range(1,steps+1):
        distance=k*step
        active=distance < (ranges-voxel_size*1.25)
        if not np.any(active): continue
        p=origin[None,:]+directions[active]*distance
        ix=np.floor((p[:,0]-voxel_origin[0])/voxel_size).astype(int)
        iy=np.floor((p[:,1]-voxel_origin[1])/voxel_size).astype(int)
        iz=np.floor((p[:,2]-voxel_origin[2])/voxel_size).astype(int)
        inside=(ix>=0)&(ix<nx)&(iy>=0)&(iy<ny)&(iz>=0)&(iz<nz)
        free[iy[inside],iz[inside],ix[inside]]=True
    ix=np.floor((ends[:,0]-voxel_origin[0])/voxel_size).astype(int)
    iy=np.floor((ends[:,1]-voxel_origin[1])/voxel_size).astype(int)
    iz=np.floor((ends[:,2]-voxel_origin[2])/voxel_size).astype(int)
    inside=(ix>=0)&(ix<nx)&(iy>=0)&(iy<ny)&(iz>=0)&(iz<nz)
    occupied[iy[inside],iz[inside],ix[inside]]=True


def capsule_cell_status(free: np.ndarray, occupied: np.ndarray, center_xz: tuple[float,float],
                        voxel_origin: np.ndarray, voxel_size: float, radius: float) -> str:
    """Conservative full-height vertical capsule column around one nav-cell centre."""
    ny,nz,nx=free.shape
    cx,cz=center_xz
    if (cx-radius < voxel_origin[0] or cx+radius > voxel_origin[0]+nx*voxel_size or
        cz-radius < voxel_origin[2] or cz+radius > voxel_origin[2]+nz*voxel_size or
        voxel_origin[1]+ny*voxel_size < voxel_origin[1]+1.85-0.12):
        return "unknown"
    ix0=int(math.floor((cx-radius-voxel_origin[0])/voxel_size))
    ix1=int(math.floor((cx+voxel_origin[0]*0+radius-voxel_origin[0])/voxel_size))
    iz0=int(math.floor((cz-radius-voxel_origin[2])/voxel_size))
    iz1=int(math.floor((cz+radius-voxel_origin[2])/voxel_size))
    xs=np.arange(max(0,ix0-1),min(nx,ix1+2))
    zs=np.arange(max(0,iz0-1),min(nz,iz1+2))
    if not len(xs) or not len(zs): return "unknown"
    xx=voxel_origin[0]+(xs+0.5)*voxel_size
    zz=voxel_origin[2]+(zs+0.5)*voxel_size
    disk=(zz[:,None]-cz)**2+(xx[None,:]-cx)**2 <= (radius+voxel_size*0.7072)**2
    if not np.any(disk): return "unknown"
    region_free=free[:,zs[:,None],xs[None,:]]
    region_occ=occupied[:,zs[:,None],xs[None,:]]
    required=np.broadcast_to(disk[None,:,:],region_free.shape)
    if np.any(region_occ & required): return "unsafe"
    if np.any((~region_free) & required): return "unknown"
    return "clear"


def build_clearance(input_root: Path, geometry_path: Path, navigation_path: Path,
                    output_path: Path, *, frame_stride: int=8, pixel_stride: int=12,
                    voxel_size: float=0.12, agent_height: float=1.85,
                    max_depth: float=8.0) -> dict:
    if frame_stride<1 or pixel_stride<1 or voxel_size<=0 or agent_height<1.85:
        raise ValueError("invalid sampling or agent parameters")
    geometry=json.loads(geometry_path.read_text(encoding="utf-8"))
    navigation=json.loads(navigation_path.read_text(encoding="utf-8"))
    if geometry.get("geometry_source")!="independent_measured_faro_point_cloud":
        raise ValueError("independent FARO geometry provenance is required")
    hashes=geometry.get("source_hashes",{})
    for key in ("faro_ply_sha256","transform_sha256","trajectory_sha256"):
        if len(str(hashes.get(key,"")))!=64: raise ValueError(f"missing provenance hash: {key}")
    grid=navigation.get("grid",{})
    agent=navigation.get("agent",{})
    indices=grid.get("walkable_cell_indices")
    if navigation.get("schema")!="panodrome.metric_navigation_grid/0.1" or not indices:
        raise ValueError("valid non-empty metric navigation grid is required")
    radius=float(agent.get("player_radius_m",0))
    if not math.isfinite(radius) or radius<=0 or radius>1.0:
        raise ValueError("navigation grid has an invalid player capsule radius")
    floor_y=-float(geometry["floor"]["offset_m"])
    origin,rotation=aligned_frame_transform(geometry)
    colors={frame_id(p):p for p in (input_root/"image").glob("*.jpg")}
    depths={frame_id(p):p for p in (input_root/"depth").glob("*.png")}
    common=sorted(set(colors)&set(depths))
    trajectory=read_trajectory(input_root/"bedroom.log")
    trajectory_hash=sha256_file(input_root/"bedroom.log")
    if trajectory_hash != hashes["trajectory_sha256"]: raise ValueError("RGB-D trajectory hash does not match FARO geometry provenance")
    if not common or len(colors)!=len(depths) or len(common)!=len(colors) or len(trajectory)!=len(common):
        raise ValueError("RGB, depth and trajectory inventories must match exactly")
    gx,gz=map(float,grid["origin_xz_m"]); cell=float(grid["cell_size_m"])
    nx=int(math.ceil(float(grid["width_cells"])*cell/voxel_size))+1
    nz=int(math.ceil(float(grid["height_cells"])*cell/voxel_size))+1
    y0=floor_y+0.12; ny=int(math.ceil((agent_height-0.12)/voxel_size))+1
    voxel_origin=np.array([gx,y0,gz],dtype=np.float64)
    free=np.zeros((ny,nz,nx),dtype=bool); occupied=np.zeros_like(free)
    fx=fy=525.0; cx=319.5; cy=239.5
    sampled_frames=0; sampled_rays=0
    us,vs=np.meshgrid(np.arange(0,640,pixel_stride),np.arange(0,480,pixel_stride))
    u=us.reshape(-1); v=vs.reshape(-1)
    for seq in range(0,len(common),frame_stride):
        fid=common[seq]
        depth=np.asarray(Image.open(depths[fid]),dtype=np.float64)/1000.0
        if depth.shape!=(480,640): raise ValueError(f"unexpected depth image shape for frame {fid}")
        d=depth[v,u]
        valid=np.isfinite(d)&(d>0.25)&(d<=max_depth)
        if not np.any(valid): continue
        dv=d[valid]; uv=u[valid]; vv=v[valid]
        camera=np.column_stack(((uv-cx)*dv/fx,(vv-cy)*dv/fy,dv))
        pose=camera_to_world(trajectory[seq][1],"camera-to-world")
        world_origin=pose[:3,3]
        room_origin=(world_origin-origin)@rotation
        world=camera@pose[:3,:3].T+world_origin[None,:]
        room=(world-origin[None,:])@rotation
        mark_ray_evidence(free,occupied,room_origin,room,voxel_origin,voxel_size,max_depth)
        sampled_frames+=1; sampled_rays+=len(room)
    tested=0; clear=0; unsafe=0; unknown=0
    cell_evidence=[]
    width=int(grid["width_cells"])
    for linear in indices:
        iz_cell=int(linear)//width; ix_cell=int(linear)%width
        x=gx+(ix_cell+0.5)*cell; z=gz+(iz_cell+0.5)*cell
        status=capsule_cell_status(free,occupied,(x,z),voxel_origin,voxel_size,
                                   radius)
        tested+=1
        cell_evidence.append({"cell_index":int(linear),"center_xz_m":[round(x,4),round(z,4)],"status":status})
        if status=="clear": clear+=1
        elif status=="unsafe": unsafe+=1
        else: unknown+=1
    coverage=clear/tested if tested else 0.0
    verified=bool(tested and unsafe==0 and unknown==0 and coverage>=0.95)
    report={
      "schema":"panodrome.vertical_clearance/0.1",
      "status":"verified" if verified else "diagnostic_only",
      "source":"independent_measured_point_cloud",
      "method":"visibility-aware RGB-D ray traversal in FARO gravity-aligned metric frame; unobserved voxels remain unknown",
      "agent":{"height_m":agent_height,"player_radius_m":radius,
               "tested_vertical_interval_m":[0.12,agent_height]},
      "voxel_size_m":voxel_size,"frame_stride":frame_stride,"pixel_stride":pixel_stride,
      "source_hashes":{"faro_ply_sha256":hashes["faro_ply_sha256"],
                       "transform_sha256":hashes["transform_sha256"],
                       "trajectory_sha256":trajectory_hash},
      "navigation_grid_sha256":hashlib.sha256(json.dumps(grid,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
      "sampled_frame_count":sampled_frames,"sampled_ray_count":sampled_rays,
      "tested_walkable_cell_count":tested,"clear_cell_count":clear,
      "unsafe_cell_count":unsafe,"unknown_cell_count":unknown,"coverage_ratio":coverage,
      "cell_evidence":cell_evidence,
      "voxel_evidence":{"observed_free_count":int(free.sum()),"occupied_count":int(occupied.sum()),
                        "unknown_count":int(free.size-np.count_nonzero(free|occupied))},
      "walkability_certified":False,
      "note":"This producer reports vertical visibility only. A diagnostic result is not certification; doorway review and browser evidence remain independent requirements."
    }
    output_path.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(output_path.with_name("redwood_vertical_clearance_voxels.npz"),
      observed_free=free,occupied=occupied,voxel_origin=voxel_origin,
      voxel_size_m=np.asarray(voxel_size),
      navigation_grid_sha256=np.asarray(report["navigation_grid_sha256"]))
    output_path.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report


def main()->int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input-root",type=Path,required=True)
    p.add_argument("--geometry",type=Path,required=True)
    p.add_argument("--navigation",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--frame-stride",type=int,default=8)
    p.add_argument("--pixel-stride",type=int,default=12)
    p.add_argument("--voxel-size",type=float,default=0.12)
    p.add_argument("--agent-height",type=float,default=1.85)
    a=p.parse_args()
    try:
        result=build_clearance(a.input_root,a.geometry,a.navigation,a.output,
          frame_stride=a.frame_stride,pixel_stride=a.pixel_stride,voxel_size=a.voxel_size,
          agent_height=a.agent_height)
        print(json.dumps(result,indent=2)); return 0
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
