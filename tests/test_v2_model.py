"""Source-tree model tests: python3 -m unittest discover -s tests -v.

Requires xacro, PyYAML and numpy. Uses source package paths rather than ROS daemons.
"""
from pathlib import Path
import importlib
import sys
import types
import unittest
import xml.etree.ElementTree as ET

import numpy as np
import xacro
import xacro.substitution_args
import yaml

PACKAGE = Path(__file__).resolve().parents[1]
SOURCE = PACKAGE.parents[2]
PACKAGES = {}
for path in SOURCE.rglob('package.xml'):
    try:
        PACKAGES[ET.parse(path).findtext('name')] = str(path.parent)
    except ET.ParseError:
        continue


def expand(variant='v2', entry='robot.xacro', **params):
    # Xacro only needs the package-share lookup; no installed ROS environment.
    previous = xacro.substitution_args._eval_find
    xacro.substitution_args._eval_find = lambda name: PACKAGES[name]
    try:
        doc = xacro.process_file(str(PACKAGE/'xacro'/entry), mappings={'variant': variant, **params})
        return ET.fromstring(doc.toxml())
    finally:
        xacro.substitution_args._eval_find = previous


def source_launch_utils():
    # Import the real common configuration/mapping functions without its ROS launch __init__.
    namespace = types.ModuleType('robot_common_launch')
    namespace.__path__ = [str(Path(PACKAGES['robot_common_launch'])/'robot_common_launch')]
    sys.modules.setdefault('robot_common_launch', namespace)
    common = types.ModuleType('robot_common_launch.common')
    common.__path__ = [str(Path(namespace.__path__[0])/'common')]
    sys.modules.setdefault('robot_common_launch.common', common)
    ament = types.ModuleType('ament_index_python')
    packages = types.ModuleType('ament_index_python.packages')
    def share(name):
        if name not in PACKAGES:
            raise LookupError(name)
        return PACKAGES[name]
    packages.get_package_share_directory = share
    sys.modules.setdefault('ament_index_python', ament)
    sys.modules.setdefault('ament_index_python.packages', packages)
    return importlib.import_module('robot_common_launch.common.robot_utils')


class V2ModelTests(unittest.TestCase):
    def check_tree(self, root, dof, base='base_footprint'):
        links = {link.get('name'): link for link in root.findall('link')}
        joints = root.findall('joint')
        self.assertEqual(len(links),len(root.findall('link')))
        parents = {j.find('child').get('link'): j.find('parent').get('link') for j in joints}
        self.assertEqual(len(parents),len(joints))
        self.assertEqual(set(links)-set(parents),{base})
        for name in links:
            seen = set()
            while name in parents:
                self.assertNotIn(name,seen)
                seen.add(name)
                name = parents[name]
            self.assertEqual(name,base)
        self.assertEqual(sum(j.get('type')!='fixed' for j in joints),dof)
        for mesh in root.iter('mesh'):
            uri = mesh.get('filename')
            self.assertTrue(uri.startswith('file://'),uri)
            self.assertTrue(Path(uri[7:]).is_file(),uri)
        for link in links.values():
            inertial = link.find('inertial')
            if inertial is None:
                continue
            mass = float(inertial.find('mass').get('value'))
            self.assertGreaterEqual(mass,0)
            if mass == 0:
                self.assertIn(link.get('name'), ['left_tcp', 'right_tcp'])
                continue
            a = {k:float(v) for k,v in inertial.find('inertia').attrib.items()}
            tensor = np.array([[a['ixx'],a['ixy'],a['ixz']],[a['ixy'],a['iyy'],a['iyz']],[a['ixz'],a['iyz'],a['izz']]])
            self.assertGreater(np.linalg.eigvalsh(tensor).min(),0,link.get('name'))
            self.assertGreaterEqual(np.linalg.eigvalsh(np.trace(tensor)/2*np.eye(3)-tensor).min(),-1e-10,link.get('name'))
        return links

    def test_legacy_defaults_and_v2_limits(self):
        expected = {'v0':(18,None,None,(-3.141592653589793,3.141592653589793),(-.785,1.57),.062),
                    '':(19,'0 0 1',.29,(-3.141592653589793,3.141592653589793),(-.785,1.57),.062),
                    'v2':(19,'0 0 1',.3,(-1.57,1.57),(-0.7853981633974483,1.4835298641951802),.068)}
        for variant,(dof,axis,upper,yaw,pitch,shoulder) in expected.items():
            with self.subTest(variant=variant):
                root = expand(variant)
                self.check_tree(root,dof)
                lift = root.find("joint[@name='lift_joint']")
                if axis is None:
                    self.assertEqual(lift.get('type'),'fixed')
                else:
                    self.assertEqual(lift.find('axis').get('xyz'),axis)
                    self.assertEqual(float(lift.find('limit').get('lower')),0)
                    self.assertEqual(float(lift.find('limit').get('upper')),upper)
                for name,bounds in [('body_joint1',yaw),('body_joint2',pitch)]:
                    limit = root.find(f"joint[@name='{name}']/limit")
                    self.assertEqual(tuple(float(limit.get(k)) for k in ['lower','upper']),bounds)
                self.assertEqual(float(root.find("joint[@name='left_arm_base_joint']/origin").get('xyz').split()[1]),shoulder)

    def test_v2_body_mass_and_full_appearance(self):
        root = expand()
        links = self.check_tree(root,19)
        expected_masses = {
            'base_link': 99.098079,
            'stand_link1': 21.526572,
            'stand_link2': 7.2206064,
            'stand_link3': 5.7111749,
            'body_link4': 15.062973,
            'body_camera1': 0.10502743,
            'body_camera2': 0.10502743,
            'head_link1': 0.43318494,
            'head_link2': 2.0873742,
            'head_camera': 0.16523366,
        }
        for name,mass in expected_masses.items():
            link = links[name]
            self.assertAlmostEqual(float(link.find('inertial/mass').get('value')),mass)
            mesh = Path(link.find('visual/geometry/mesh').get('filename').removeprefix('file://'))
            shared_meshes = Path(PACKAGES['fiveages_w2_common_description'])/'meshes'
            self.assertTrue(mesh.is_relative_to(shared_meshes))
            self.assertEqual(mesh.parent.name,'v2')
            self.assertIsNone(link.find('visual/material'))
        self.assertAlmostEqual(sum(float(links[name].find('inertial/mass').get('value')) for name in expected_masses),151.51525296)
        self.assertEqual(root.find("joint[@name='head_joint1']/axis").get('xyz'),'0 0 1')
        self.assertEqual(root.find("joint[@name='head_joint2']/axis").get('xyz'),'0 1 0')

    def test_body_cameras_share_asset_and_inertial_with_distinct_mounts(self):
        root = expand()
        cameras = [root.find(f"link[@name='body_camera{i}']") for i in (1,2)]
        for tag in ['inertial','visual','collision']:
            self.assertEqual(ET.tostring(cameras[0].find(tag)),
                             ET.tostring(cameras[1].find(tag)))
        mesh = cameras[0].find('visual/geometry/mesh').get('filename')
        self.assertTrue(mesh.endswith('/sensors/v2/body_camera.glb'))
        expected_mounts = {
            'body_camera1_joint': ([0.0953754267423855, 0.0249999999990852, 0.0665133286334955],
                                   [-2.25671072282901, 0, -1.57079632678594]),
            'body_camera2_joint': ([0.0988136910605177, 0.0249999999954783, 0.289549659068424],
                                   [-1.95476876223401, 0, -1.57079632678781]),
        }
        for name,(xyz,rpy) in expected_mounts.items():
            joint = root.find(f"joint[@name='{name}']")
            self.assertEqual(joint.get('type'),'fixed')
            self.assertEqual(joint.find('parent').get('link'),'body_link4')
            for field,expected in [('xyz',xyz),('rpy',rpy)]:
                np.testing.assert_allclose(
                    np.fromstring(joint.find('origin').get(field),sep=' '),
                    expected,rtol=0,atol=1e-14)

    def test_control_interfaces_and_collision_modes(self):
        for hardware in ['mock_components','real','gz','isaac']:
            with self.subTest(hardware=hardware):
                root = expand(entry='ros2_control/robot.xacro',ros2_control_hardware_type=hardware)
                self.check_tree(root,19)
                controlled = [j.get('name') for c in root.findall('ros2_control') for j in c.findall('joint')]
                movable = [j.get('name') for j in root.findall('joint') if j.get('type')!='fixed']
                self.assertCountEqual(controlled,movable)
        for mode in ['simple','convex','none']:
            self.check_tree(expand(collider=mode),19)

    def test_overrides_and_gripper(self):
        root = expand(type='rg75')
        self.check_tree(root,23)
        root = expand(left_arm_mount_xyz='0 .07 0',torso_mount_xyz='0 0 .1')
        self.assertEqual(root.find("joint[@name='left_arm_base_joint']/origin").get('xyz'),'0 .07 0')
        self.assertEqual(root.find("joint[@name='torso_mount_joint']/origin").get('xyz'),'0 0 .1')

    def test_actual_launch_overlay_and_planning(self):
        utils = source_launch_utils()
        config,_,meta = utils.load_robot_config('fiveages_s2r','ros2_control','',robot_variant='v2',hardware='mock_components')
        self.assertTrue(meta.variant_overlay_applied)
        self.assertEqual(len(config['ocs2_wbc_controller']['ros__parameters']['joints']),19)
        for key in ['ocs2_wbc_controller','body_joint_controller']:
            self.assertAlmostEqual(config[key]['ros__parameters']['waist_single_joint_offset'],.5716849115129)
            self.assertEqual(config[key]['ros__parameters']['waist_single_joint_direction'],1)
        arm = config['ocs2_arm_controller']['ros__parameters']
        self.assertEqual(arm['robot_name'],'ar5_ccs')
        self.assertEqual(arm['info_file_name'],'task')
        args = importlib.import_module('robot_common_launch.common.launch_arg_utils')
        self.assertFalse(args.robot_xacro_declares_arg('fiveages_s2r', 'topology'))
        # Test CLI and normalized profile variant paths through actual common functions.
        args = importlib.import_module('robot_common_launch.common.launch_arg_utils')
        for cli,profile in [({'variant':'v2'},{}),({}, {'xacro':{'variant':'v2'}})]:
            self.assertEqual(args.resolve_robot_variant(cli,profile,'fiveages_s2r'),'v2')
        mapping = utils._planning_xacro_mappings('mock_components',{'robot':'fiveages_s2r','variant':'v2'},planning_scope='arms',planning_robot_name='ar5_ccs')
        self.assertEqual(mapping['topology'],'dual')
        self.assertEqual(mapping['variant'],'v2')
        self.assertEqual(mapping['eef_fixed_joints'],'true')
        self.assertTrue((Path(PACKAGES['ar5_ccs_description'])/'config/ocs2/task.info').is_file())


if __name__ == '__main__':
    unittest.main()
