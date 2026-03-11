# Make coding more python3-ish
from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import pytest

from . import cephadm_test_common
from ansible_collections.stackhpc.cephadm.plugins.modules \
    import cephadm_ec_profile
from mock.mock import patch

fake_name = 'myprofile'
fake_image = 'quay.io/ceph/ceph:v19'
fake_fsid = 'd3c8a9f4-1b2e-4f6a-9c0d-8e7f6a5b4c3d'
fake_hostname = 'mon1'
fake_config = '/var/lib/ceph/{0}/mon.{1}/config'.format(
    fake_fsid, fake_hostname)


class TestCephEcProfileCmdGenerators(object):

    def test_create_profile_without_options(self):
        cmd = cephadm_ec_profile.create_profile(
            None, fake_name, '4', '2', None, None, None, None, None)
        assert cmd == [
            'cephadm', '--timeout', '60', 'shell', '--', 'ceph',
            'osd', 'erasure-code-profile', 'set', fake_name, 'k=4', 'm=2',
        ]

    def test_create_profile_with_image_fsid_hostname(self):
        cmd = cephadm_ec_profile.create_profile(
            None, fake_name, '4', '2', '128', 'ssd', 'host', None,
            'jerasure',
            image=fake_image, fsid=fake_fsid,
            hostname=fake_hostname)
        assert cmd == [
            'cephadm', '--timeout', '60', '--image', fake_image, 'shell',
            '--fsid', fake_fsid, '--config', fake_config, '--', 'ceph',
            'osd', 'erasure-code-profile', 'set', fake_name, 'k=4', 'm=2',
            'stripe_unit=128', 'crush-device-class=ssd',
            'crush-failure-domain=host', 'plugin=jerasure',
        ]

    def test_create_profile_force_with_image_fsid_hostname(self):
        cmd = cephadm_ec_profile.create_profile(
            None, fake_name, '4', '2', '128', 'ssd', 'host', None,
            'jerasure',
            image=fake_image, fsid=fake_fsid,
            hostname=fake_hostname, force=True)
        assert cmd == [
            'cephadm', '--timeout', '60', '--image', fake_image, 'shell',
            '--fsid', fake_fsid, '--config', fake_config, '--', 'ceph',
            'osd', 'erasure-code-profile', 'set', fake_name, 'k=4', 'm=2',
            'stripe_unit=128', 'crush-device-class=ssd',
            'crush-failure-domain=host', 'plugin=jerasure', '--force',
        ]


class TestCephEcProfileModule(object):

    @patch('ansible.module_utils.basic.AnsibleModule.exit_json')
    @patch('ansible.module_utils.basic.AnsibleModule.run_command')
    def test_create_non_existing_profile(self, m_run_command, m_exit_json):
        args = {
            'name': fake_name,
            'state': 'present',
            'k': '4',
            'm': '2',
            'stripe_unit': '128',
            'crush_device_class': 'ssd',
            'crush_failure_domain': 'host',
            'plugin': 'jerasure',
            'image': fake_image,
            'fsid': fake_fsid,
            'hostname': fake_hostname,
        }
        with cephadm_test_common.set_module_args(args):
            m_exit_json.side_effect = cephadm_test_common.exit_json
            m_run_command.side_effect = [
                (2, '', "Error ENOENT: no profile '{0}'".format(
                    fake_name)),
                (0, '', ''),
            ]

            with pytest.raises(
                    cephadm_test_common.AnsibleExitJson) as result:
                cephadm_ec_profile.main()

            result = result.value.args[0]
            assert result['changed']
            assert result['rc'] == 0
            assert result['cmd'] == [
                'cephadm', '--timeout', '60', '--image', fake_image,
                'shell', '--fsid', fake_fsid, '--config', fake_config,
                '--', 'ceph', 'osd', 'erasure-code-profile', 'set',
                fake_name, 'k=4', 'm=2', 'stripe_unit=128',
                'crush-device-class=ssd', 'crush-failure-domain=host',
                'plugin=jerasure',
            ]

    @patch('ansible.module_utils.basic.AnsibleModule.exit_json')
    @patch('ansible.module_utils.basic.AnsibleModule.run_command')
    def test_update_existing_profile(self, m_run_command, m_exit_json):
        args = {
            'name': fake_name,
            'state': 'present',
            'k': '4',
            'm': '2',
            'stripe_unit': '128',
            'crush_device_class': 'ssd',
            'crush_failure_domain': 'host',
            'plugin': 'jerasure',
            'image': fake_image,
            'fsid': fake_fsid,
            'hostname': fake_hostname,
        }
        with cephadm_test_common.set_module_args(args):
            m_exit_json.side_effect = cephadm_test_common.exit_json
            m_run_command.side_effect = [
                (0, '{"k": "2", "m": "2", "plugin": "jerasure"}', ''),
                (0, '', ''),
            ]

            with pytest.raises(
                    cephadm_test_common.AnsibleExitJson) as result:
                cephadm_ec_profile.main()

            result = result.value.args[0]
            assert result['changed']
            assert result['rc'] == 0
            assert result['cmd'] == [
                'cephadm', '--timeout', '60', '--image', fake_image,
                'shell', '--fsid', fake_fsid, '--config', fake_config,
                '--', 'ceph', 'osd', 'erasure-code-profile', 'set',
                fake_name, 'k=4', 'm=2', 'stripe_unit=128',
                'crush-device-class=ssd', 'crush-failure-domain=host',
                'plugin=jerasure', '--force',
            ]
