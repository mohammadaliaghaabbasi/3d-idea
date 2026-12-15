# Redwood Bedroom FARO ground-truth reference

- Official dataset: https://www.redwood-data.org/indoor_lidar_rgbd/
- Official download page: https://www.redwood-data.org/indoor_lidar_rgbd/download.html
- Scene: Bedroom, 21.01 m²
- Ground truth: merged & resampled FARO Focus 3D X330 HDR point cloud, PLY, approximately 0.2 GB.
- Public-domain license with attribution; cite Park, Zhou & Koltun, "Colored Point Cloud Registration Revisited", ICCV 2017.
- Public Google Drive file ID used by the independent johnathanchiu/roomform sample instructions: 0B-ePgl6HF260N0tCdzA2Zm5JdTQ. This ID is a download locator, not the canonical dataset publisher.
- Initial FARO-to-RGB-D trajectory rigid transform is copied from HrishikeshVish/nieo/dataset/redwood_bedroom_gt_registration.txt. That project documents a 2.4 cm median frame-to-ground-truth residual for its alignment. We treat it only as an initial alignment and independently recompute residuals for Panodrome.
- The transformation is rigid (no scale). Its scale suitability must be checked separately against the RGB-D reconstruction.
