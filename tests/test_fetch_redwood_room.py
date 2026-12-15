import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from fetch_redwood_room import parse_bedroom_assets


HTML = """
<table>
<tr>
  <th>Name</th><th>Area</th><th>LiDAR scan</th><th>RGB-D sequence</th>
  <th>Fragments</th><th>Our reconstruction</th><th>Camera poses</th>
</tr>
<tr>
  <td>Bedroom</td><td>21.01</td>
  <td><a href="raw.zip">raw</a> / <a href="merged.zip">merged</a> /
      <a href="merged_resampled.zip">merged &amp; resampled</a></td>
  <td><a href="rgbd.zip">RGB-D</a></td>
  <td><a href="fragments.zip">fragments</a></td>
  <td><a href="mesh.ply">mesh</a></td>
  <td><a href="poses.log">poses</a></td>
</tr>
</table>
"""


class RedwoodAssetTableTests(unittest.TestCase):
    def test_extracts_only_official_bedroom_asset_links(self):
        assets = parse_bedroom_assets(HTML, "https://example.org/data/download.html")
        self.assertEqual(
            set(assets),
            {"lidar_merged_resampled", "rgbd_sequence", "dataset_reconstruction", "camera_poses"},
        )
        self.assertEqual(
            assets["lidar_merged_resampled"]["url"],
            "https://example.org/data/merged_resampled.zip",
        )
        self.assertEqual(assets["rgbd_sequence"]["url"], "https://example.org/data/rgbd.zip")
        self.assertEqual(assets["dataset_reconstruction"]["url"], "https://example.org/data/mesh.ply")
        self.assertEqual(assets["camera_poses"]["url"], "https://example.org/data/poses.log")

    def test_refuses_incomplete_download_table(self):
        with self.assertRaisesRegex(ValueError, "seven expected columns"):
            parse_bedroom_assets("<table><tr><td>Bedroom</td></tr></table>")


if __name__ == "__main__":
    unittest.main()
