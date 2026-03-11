# Make coding more python3-ish
from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from . import cephadm_test_common
from ansible_collections.stackhpc.cephadm.plugins.modules \
    import cephadm_pool
from mock.mock import patch

fake_pool_name = 'mypool'
fake_image = 'quay.io/ceph/ceph:v19'
fake_fsid = 'd3c8a9f4-1b2e-4f6a-9c0d-8e7f6a5b4c3d'
fake_hostname = 'mon1'
fake_config = '/var/lib/ceph/{0}/mon.{1}/config'.format(
    fake_fsid, fake_hostname)

# Mirrors the user_pool_config dict built in cephadm_pool.run_module()
# for a replicated pool with pg autoscale on and no target size ratio.
fake_user_pool_config = {
    'pool_name': {'value': fake_pool_name},
    'pg_num': {'value': None, 'cli_set_opt': 'pg_num'},
    'pgp_num': {'value': None, 'cli_set_opt': 'pgp_num'},
    'pg_autoscale_mode': {'value': 'on',
                          'cli_set_opt': 'pg_autoscale_mode'},
    'target_size_ratio': {'value': None,
                          'cli_set_opt': 'target_size_ratio'},
    'application': {'value': None},
    'type': {'value': 'replicated'},
    'erasure_profile': {'value': 'default'},
    'crush_rule': {'value': 'replicated_rule',
                   'cli_set_opt': 'crush_rule'},
    'expected_num_objects': {'value': '0'},
    'size': {'value': None, 'cli_set_opt': 'size'},
    'min_size': {'value': None},
    'allow_ec_overwrites': {'value': False},
}


class TestCephPoolCmdGenerators(object):

    def test_generate_ceph_cmd_without_options(self):
        cmd = cephadm_pool.generate_ceph_cmd(
            sub_cmd=['osd', 'pool'], args=['ls', '-f', 'json'])
        assert cmd == [
            'cephadm', '--timeout', '60', 'shell', '--', 'ceph',
            'osd', 'pool', 'ls', '-f', 'json',
        ]

    def test_generate_ceph_cmd_with_fsid_only(self):
        cmd = cephadm_pool.generate_ceph_cmd(
            sub_cmd=['osd', 'pool'], args=['ls', '-f', 'json'],
            fsid=fake_fsid)
        assert cmd == [
            'cephadm', '--timeout', '60', 'shell', '--fsid', fake_fsid,
            '--', 'ceph', 'osd', 'pool', 'ls', '-f', 'json',
        ]

    def test_generate_ceph_cmd_with_image_fsid_hostname(self):
        cmd = cephadm_pool.generate_ceph_cmd(
            sub_cmd=['osd', 'pool'], args=['ls', '-f', 'json'],
            image=fake_image, fsid=fake_fsid, hostname=fake_hostname)
        assert cmd == [
            'cephadm', '--timeout', '60', '--image', fake_image, 'shell',
            '--fsid', fake_fsid, '--config', fake_config, '--', 'ceph',
            'osd', 'pool', 'ls', '-f', 'json',
        ]

    def test_list_pools_with_image_fsid_hostname(self):
        cmd = cephadm_pool.list_pools(
            False, image=fake_image, fsid=fake_fsid,
            hostname=fake_hostname)
        assert cmd == [
            'cephadm', '--timeout', '60', '--image', fake_image, 'shell',
            '--fsid', fake_fsid, '--config', fake_config, '--', 'ceph',
            'osd', 'pool', 'ls', '-f', 'json',
        ]

    def test_list_pools_details_with_image_fsid_hostname(self):
        cmd = cephadm_pool.list_pools(
            True, image=fake_image, fsid=fake_fsid,
            hostname=fake_hostname)
        assert cmd == [
            'cephadm', '--timeout', '60', '--image', fake_image, 'shell',
            '--fsid', fake_fsid, '--config', fake_config, '--', 'ceph',
            'osd', 'pool', 'ls', 'detail', '-f', 'json',
        ]

    def test_create_pool_without_options(self):
        cmd = cephadm_pool.create_pool(
            fake_pool_name, fake_user_pool_config)
        assert cmd == [
            'cephadm', '--timeout', '60', 'shell', '--', 'ceph',
            'osd', 'pool', 'create', fake_pool_name, 'replicated',
            'replicated_rule', '--expected_num_objects', '0',
            '--autoscale-mode', 'on',
        ]

    def test_create_pool_with_image_fsid_hostname(self):
        cmd = cephadm_pool.create_pool(
            fake_pool_name, fake_user_pool_config,
            image=fake_image, fsid=fake_fsid,
            hostname=fake_hostname)
        assert cmd == [
            'cephadm', '--timeout', '60', '--image', fake_image, 'shell',
            '--fsid', fake_fsid, '--config', fake_config, '--', 'ceph',
            'osd', 'pool', 'create', fake_pool_name, 'replicated',
            'replicated_rule', '--expected_num_objects', '0',
            '--autoscale-mode', 'on',
        ]

    def test_enable_application_pool_with_image_fsid_hostname(self):
        cmd = cephadm_pool.enable_application_pool(
            fake_pool_name, 'rbd',
            image=fake_image, fsid=fake_fsid,
            hostname=fake_hostname)
        assert cmd == [
            'cephadm', '--timeout', '60', '--image', fake_image, 'shell',
            '--fsid', fake_fsid, '--config', fake_config, '--', 'ceph',
            'osd', 'pool', 'application', 'enable',
            fake_pool_name, 'rbd',
        ]

    def test_disable_application_pool_with_image_fsid_hostname(self):
        cmd = cephadm_pool.disable_application_pool(
            fake_pool_name, 'rbd',
            image=fake_image, fsid=fake_fsid,
            hostname=fake_hostname)
        assert cmd == [
            'cephadm', '--timeout', '60', '--image', fake_image, 'shell',
            '--fsid', fake_fsid, '--config', fake_config, '--', 'ceph',
            'osd', 'pool', 'application', 'disable',
            fake_pool_name, 'rbd', '--yes-i-really-mean-it',
        ]


class TestCephPoolModule(object):

    @patch('ansible.module_utils.basic.AnsibleModule.exit_json')
    @patch('ansible.module_utils.basic.AnsibleModule.run_command')
    def test_list_pools(self, m_run_command, m_exit_json):
        args = {
            'name': fake_pool_name,
            'state': 'list',
            'image': fake_image,
            'fsid': fake_fsid,
            'hostname': fake_hostname,
        }
        with cephadm_test_common.set_module_args(args):
            m_exit_json.side_effect = cephadm_test_common.exit_json
            m_run_command.return_value = (0, 'stdout', 'stderr')

            with pytest.raises(
                    cephadm_test_common.AnsibleExitJson) as result:
                cephadm_pool.main()

            result = result.value.args[0]
            assert not result['changed']
            assert result['rc'] == 0
            assert result['cmd'] == [
                'cephadm', '--timeout', '60', '--image', fake_image,
                'shell', '--fsid', fake_fsid, '--config', fake_config,
                '--', 'ceph', 'osd', 'pool', 'ls', '-f', 'json',
            ]

    @patch('ansible.module_utils.basic.AnsibleModule.exit_json')
    @patch('ansible.module_utils.basic.AnsibleModule.run_command')
    def test_create_non_existing_pool(self, m_run_command, m_exit_json):
        args = {
            'name': fake_pool_name,
            'state': 'present',
            'application': 'rbd',
            'image': fake_image,
            'fsid': fake_fsid,
            'hostname': fake_hostname,
        }
        with cephadm_test_common.set_module_args(args):
            m_exit_json.side_effect = cephadm_test_common.exit_json
            m_run_command.side_effect = [
                (2, '', "Error ENOENT: no pool named '{0}'".format(
                    fake_pool_name)),
                (0, '', ''),
                (0, '', ''),
            ]

            with pytest.raises(
                    cephadm_test_common.AnsibleExitJson) as result:
                cephadm_pool.main()

            result = result.value.args[0]
            assert result['changed']
            assert result['rc'] == 0
            assert m_run_command.call_args_list[1][0][0] == [
                'cephadm', '--timeout', '60', '--image', fake_image,
                'shell', '--fsid', fake_fsid, '--config', fake_config,
                '--', 'ceph', 'osd', 'pool', 'create', fake_pool_name,
                'replicated', 'replicated_rule',
                '--expected_num_objects', '0', '--autoscale-mode', 'on',
            ]
            assert m_run_command.call_args_list[2][0][0] == [
                'cephadm', '--timeout', '60', '--image', fake_image,
                'shell', '--fsid', fake_fsid, '--config', fake_config,
                '--', 'ceph', 'osd', 'pool', 'application', 'enable',
                fake_pool_name, 'rbd',
            ]
