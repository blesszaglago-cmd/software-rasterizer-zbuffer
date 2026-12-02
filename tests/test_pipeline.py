import tempfile
from dataclasses import replace
from pathlib import Path
import unittest

import numpy as np

from rasterizer import RenderOptions, make_scene, render
from rasterizer.geometry import CLIP_PLANES, clip_polygon, triangulate_polygon
from rasterizer.lighting import illuminate
from rasterizer.math3d import (interpolate, look_at, normalize, perspective, rotation_y,
                               scaling, transform_normals, transform_points, translation, viewport)
from rasterizer.mesh import Mesh, parse_obj
from rasterizer.raster import triangle_samples
from rasterizer.scenes import Scene


class MatrixTests(unittest.TestCase):
    def test_camera_moves_eye_to_origin_and_target_down_negative_z(self):
        matrix = look_at((0, 0, 3), (0, 0, 0))
        actual = transform_points(np.array([[0, 0, 3], [0, 0, 0]]), matrix)
        np.testing.assert_allclose(actual, [[0, 0, 0, 1], [0, 0, -3, 1]])

    def test_projection_maps_near_and_far_boundaries(self):
        clip = transform_points(np.array([[0, 0, -.1], [0, 0, -30]]), perspective(45, 4 / 3, .1, 30))
        np.testing.assert_allclose(clip[:, 2] / clip[:, 3], [-1, 1])

    def test_viewport_maps_boundaries_and_flips_y(self):
        np.testing.assert_allclose(viewport(np.array([[-1., 1, -1], [1., -1, 1]]), 640, 480),
                                   [[0, 0, 0], [640, 480, 1]])

    def test_model_composition_order(self):
        result = transform_points(np.array([[1., 0, 0]]), translation(2, 0, 0) @ rotation_y(90) @ scaling(2))
        np.testing.assert_allclose(result, [[2, 0, -2, 1]], atol=1e-12)

    def test_normal_uses_inverse_transpose_under_nonuniform_scale(self):
        actual = transform_normals(np.array([[1., 1, 0]]), scaling(2, 1, 1))
        np.testing.assert_allclose(actual, normalize([[.5, 1, 0]]))

    def test_invalid_camera_and_projection_are_rejected(self):
        with self.assertRaises(ValueError):
            look_at((0, 0, 0), (0, 1, 0))
        with self.assertRaises(ValueError):
            perspective(45, 1, 2, 1)


class CoverageTests(unittest.TestCase):
    def samples(self, triangle, backend="numpy"):
        return triangle_samples(np.array(triangle, float), 8, 8, backend)

    def test_adjacent_triangles_fill_rectangle_without_overlap_or_gaps(self):
        for backend in ("scalar", "numpy"):
            masks = []
            for triangle in ([[0, 0], [4, 0], [4, 4]], [[0, 0], [4, 4], [0, 4]]):
                x, y, _ = self.samples(triangle, backend)
                mask = np.zeros((8, 8), int)
                mask[y, x] = 1
                masks.append(mask)
            expected = np.zeros((8, 8), int)
            expected[:4, :4] = 1
            np.testing.assert_array_equal(masks[0] + masks[1], expected)

    def test_winding_changes_attribute_order_but_preserves_coverage(self):
        points = np.array([[.25, .25], [6.25, .25], [.25, 6.25]])
        for order in ([0, 1, 2], [0, 2, 1]):
            x, y, bary = self.samples(points[order])
            np.testing.assert_allclose(bary.sum(axis=1), 1)
            np.testing.assert_allclose(bary @ points[order], np.column_stack([x + .5, y + .5]))

    def test_degenerate_and_offscreen_triangles_have_no_samples(self):
        for triangle in ([[0, 0], [1, 1], [2, 2]], [[20, 20], [25, 20], [20, 25]]):
            self.assertEqual(len(self.samples(triangle)[0]), 0)

    def test_backends_agree_on_fractional_and_reversed_triangles(self):
        for triangle in ([[.13, -.2], [7.3, 2.1], [1.7, 7.8]], [[1.7, 7.8], [7.3, 2.1], [.13, -.2]]):
            scalar = self.samples(triangle, "scalar")
            vector = self.samples(triangle, "numpy")
            for a, b in zip(scalar, vector):
                np.testing.assert_array_equal(a, b)


class ClippingTests(unittest.TestCase):
    def test_near_plane_makes_quad_and_interpolates_attributes(self):
        packed = np.array([[-.5, -.5, 0, 1, 0], [.5, -.5, 0, 1, 0], [0, .5, -2, 1, 1.]])
        polygon = clip_polygon(packed)
        self.assertEqual(len(polygon), 4)
        self.assertEqual(len(triangulate_polygon(polygon)), 2)
        self.assertTrue(np.all(polygon[:, :4] @ CLIP_PLANES.T >= -1e-12))
        intersections = polygon[np.isclose(polygon[:, 2], -1)]
        np.testing.assert_allclose(intersections[:, 4], .5)

    def test_all_six_planes_clip(self):
        for axis in range(3):
            for sign in (-1, 1):
                packed = np.array([[-.2, -.2, 0, 1.], [.2, -.2, 0, 1.], [0, .2, 0, 1.]])
                packed[2, axis] = 2 * sign
                polygon = clip_polygon(packed)
                self.assertGreaterEqual(len(polygon), 3)
                self.assertTrue(np.all(polygon @ CLIP_PLANES.T >= -1e-12))

    def test_triangle_behind_camera_is_rejected(self):
        polygon = clip_polygon(np.array([[0, 0, 0, -1.], [.1, 0, 0, -1.], [0, .1, 0, -1.]]))
        self.assertEqual(len(polygon), 0)

    def test_triangle_crossing_eye_plane_stays_finite(self):
        mesh = Mesh([[-.6, -.6, -1.2], [.6, -.6, -1.2], [0, .3, .2]], [[0, 1, 2]])
        scene = Scene(mesh, eye=(0, 0, 0), target=(0, 0, -1), near=.2, unlit=True)
        result = render(scene, RenderOptions(width=96, height=72, cull=False))
        self.assertGreater(result.stats["visible_pixels"], 0)
        self.assertTrue(np.isfinite(result.depth[np.isfinite(result.depth)]).all())
        self.assertGreaterEqual(float(result.depth.min()), 0)


class InterpolationTests(unittest.TestCase):
    def test_perspective_interpolation_matches_known_fraction(self):
        attrs = np.array([[0, 0], [1, 0], [0, 1.]])
        bary = np.array([[.25, .25, .5]])
        np.testing.assert_allclose(interpolate(attrs, bary, [1, 2, 4], True), [[.25, .25]])
        np.testing.assert_allclose(interpolate(attrs, bary, [1, 2, 4], False), [[.25, .5]])

    def test_equal_depth_attributes_match_affine_interpolation(self):
        attrs = np.arange(9).reshape(3, 3)
        bary = np.array([[.2, .3, .5], [.7, .1, .2]])
        np.testing.assert_allclose(interpolate(attrs, bary, [2, 2, 2]), bary @ attrs)

    def test_ndc_depth_is_linear_without_second_perspective_correction(self):
        # Screen-space triangle corners at pixel-centre coordinates (10.5,10.5),
        # (50.5,10.5), (10.5,50.5), with unequal clip w.
        width, height = 64, 64
        screen = np.array([[10.5, 10.5], [50.5, 10.5], [10.5, 50.5]])
        distances = np.array([1., 2., 4.])
        f = 1 / np.tan(np.radians(45) / 2)
        x = (2 * screen[:, 0] / width - 1) * distances / f
        y = (1 - 2 * screen[:, 1] / height) * distances / f
        positions = np.column_stack([x, y, -distances])
        scene = Scene(Mesh(positions, [[0, 2, 1]]), eye=(0, 0, 0), target=(0, 0, -1),
                      near=.1, far=10, unlit=True)
        result = render(scene, RenderOptions(width=width, height=height, cull=False))
        projection = perspective(45, 1, .1, 10)
        clip = transform_points(positions, projection)
        expected = np.array([.5, .25, .25]) @ ((clip[:, 2] / clip[:, 3] + 1) / 2)
        self.assertAlmostEqual(result.depth[20, 20], expected, places=12)


class ObjTests(unittest.TestCase):
    def test_negative_indices_and_quad_triangulation(self):
        mesh = parse_obj("v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf -4 -3 -2 -1\n")
        np.testing.assert_array_equal(mesh.triangles, [[0, 1, 2], [0, 2, 3]])
        np.testing.assert_allclose(mesh.normals, np.broadcast_to([0, 0, 1], (2, 3, 3)))

    def test_distinct_normal_uv_indices_and_double_slash(self):
        prefix = "v 0 0 0\nv 1 0 0\nv 0 1 0\nvt .2 .3\nvt .7 .8\nvn 0 0 1\n"
        mesh = parse_obj(prefix + "f 1/2/1 2/1/1 3//1\n")
        np.testing.assert_allclose(mesh.uvs, [[[.7, .8], [.2, .3], [0, 0]]])
        np.testing.assert_allclose(mesh.normals[0], [[0, 0, 1]] * 3)

    def test_invalid_indices_empty_mesh_and_nonfinite_positions_rejected(self):
        for obj in ("", "v 0 0 0\nf 0 1 1", "v nan 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3"):
            with self.assertRaises(ValueError):
                parse_obj(obj)


class RenderingTests(unittest.TestCase):
    options = RenderOptions(width=96, height=72)

    def test_z_buffer_is_independent_of_triangle_submission_order(self):
        scene = make_scene("overlap")
        original = render(scene, self.options)
        mesh = scene.mesh
        reversed_mesh = Mesh(mesh.positions, mesh.triangles[::-1], mesh.normals[::-1],
                             mesh.uvs[::-1], mesh.colors[::-1])
        scene.mesh = reversed_mesh
        actual = render(scene, self.options)
        np.testing.assert_array_equal(actual.image, original.image)
        np.testing.assert_allclose(actual.depth, original.depth)

    def test_back_face_culling_reduces_cube_work_without_changing_visible_image(self):
        on = render(make_scene("cube", 25), self.options)
        off = render(make_scene("cube", 25), replace(self.options, cull=False))
        self.assertGreater(on.stats["culled_triangles"], 0)
        np.testing.assert_array_equal(on.image, off.image)
        np.testing.assert_allclose(on.depth, off.depth)

    def test_three_shading_methods_produce_distinct_images(self):
        images = [render(make_scene("teapot", -20), replace(self.options, shading=s)).image
                  for s in ("flat", "gouraud", "phong")]
        for i in range(3):
            for j in range(i + 1, 3):
                self.assertFalse(np.array_equal(images[i], images[j]))

    def test_light_types_produce_distinct_images(self):
        images = [render(make_scene("cube", 20), replace(self.options, lights=s)).image
                  for s in ("directional", "point", "both")]
        self.assertFalse(np.array_equal(images[0], images[1]))
        self.assertFalse(np.array_equal(images[0], images[2]))

    def test_point_light_attenuates_with_distance(self):
        lit = illuminate([[2.6, 2.8, 0], [2.6, 2.8, -3]], [[0, 0, 1]] * 2,
                         [2.6, 2.8, 10], [.2, .2, .2], "point")
        self.assertTrue(np.all(lit[0] > lit[1]))

    def test_checkerboard_reveals_affine_error(self):
        scene = make_scene("checkerboard")
        correct = render(scene, self.options)
        affine = render(scene, replace(self.options, perspective_correct=False))
        np.testing.assert_allclose(correct.depth, affine.depth)
        self.assertGreater(int(np.any(correct.image != affine.image, axis=2).sum()), 500)

    def test_near_clip_generates_visible_geometry_and_valid_depth(self):
        result = render(make_scene("clipping"), self.options)
        self.assertEqual(result.stats["clipped_triangles"], 1)
        self.assertGreater(result.stats["visible_pixels"], 0)
        valid = result.depth[np.isfinite(result.depth)]
        self.assertTrue(np.all((valid >= 0) & (valid <= 1)))

    def test_reference_and_optimised_images_match_on_all_scenes(self):
        for name in ("teapot", "cube", "triangle", "overlap", "checkerboard", "clipping"):
            with self.subTest(scene=name):
                scene = make_scene(name)
                scalar = render(scene, replace(self.options, backend="scalar"))
                vector = render(scene, self.options)
                np.testing.assert_array_equal(scalar.image, vector.image)
                np.testing.assert_allclose(scalar.depth, vector.depth, rtol=0, atol=1e-12)

    def test_empty_depth_visualisation_is_black(self):
        mesh = Mesh([[-1, -1, 1], [1, -1, 1], [0, 1, 1]], [[0, 1, 2]])
        result = render(Scene(mesh, eye=(0, 0, 0), target=(0, 0, -1)), self.options)
        self.assertEqual(result.stats["visible_pixels"], 0)
        self.assertEqual(int(np.array(result.depth_image()).sum()), 0)

    def test_options_reject_invalid_values(self):
        for values in ({"width": 0}, {"width": True}, {"backend": "gpu"}, {"shading": "unknown"}, {"cull": "false"}):
            with self.assertRaises(ValueError):
                RenderOptions(**values)


if __name__ == "__main__":
    unittest.main()
