# Copyright The Cloud Custodian Authors.
# SPDX-License-Identifier: Apache-2.0
"""
TaurusDB 单元测试

测试覆盖 taurusdb.py 中所有的 Filter 和 Action 类:
- Filters: ssl-disabled, consecutive-snapshots, backup-policy-disabled,
           db-cluster-parameter, eip, encrypted-backup-disabled,
           audit-log-disabled, lts-log-disabled, auto-upgrade-disabled
- Actions: delete, snapshot, retention, set-backup-policy, set-security-group,
           update-port, enable-ssl, disable-ssl, attach-eip, detach-eip,
           restart, update-instance-parameter, enable-encrypted-backup,
           enable-audit-log, upgrade-database-version
"""

from huaweicloud_common import BaseTest


class TaurusDBTest(BaseTest):

    # =========================
    # Resource Query Test
    # =========================
    def test_taurusdb_query(self):
        """测试 TaurusDB 实例查询"""
        factory = self.replay_flight_data('taurusdb_query')
        p = self.load_policy({
            'name': 'taurusdb-query-test',
            'resource': 'huaweicloud.taurusdb'},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0]['name'], 'taurusdb-instance-example')

    # =========================
    # Filter Tests
    # =========================

    def test_filter_ssl_disabled(self):
        """测试 ssl-disabled filter - 过滤未开启 SSL 的实例"""
        factory = self.replay_flight_data('taurusdb_filter_ssl_disabled')
        p = self.load_policy({
            'name': 'taurusdb-ssl-disabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'ssl-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0]['enable_ssl'], False)

    def test_filter_ssl_enabled(self):
        """测试 ssl-disabled filter - 反向测试（已开启 SSL）"""
        factory = self.replay_flight_data('taurusdb_filter_ssl_enabled')
        p = self.load_policy({
            'name': 'taurusdb-ssl-enabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'ssl-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    def test_filter_consecutive_snapshots(self):
        """测试 consecutive-snapshots filter - 连续快照检查"""
        factory = self.replay_flight_data('taurusdb_filter_consecutive_snapshots')
        p = self.load_policy({
            'name': 'taurusdb-consecutive-snapshots-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'consecutive-snapshots',
                'days': 7
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_consecutive_snapshots_no_backup(self):
        """测试 consecutive-snapshots filter - 无快照的情况"""
        factory = self.replay_flight_data('taurusdb_filter_consecutive_snapshots_no_backup')
        p = self.load_policy({
            'name': 'taurusdb-no-backup-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'consecutive-snapshots',
                'days': 7
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    def test_filter_backup_policy_disabled(self):
        """测试 backup-policy-disabled filter - 未开启备份策略"""
        factory = self.replay_flight_data('taurusdb_filter_backup_policy_disabled')
        p = self.load_policy({
            'name': 'taurusdb-backup-disabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'backup-policy-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_backup_policy_enabled(self):
        """测试 backup-policy-disabled filter - 已开启备份策略"""
        factory = self.replay_flight_data('taurusdb_filter_backup_policy_enabled')
        p = self.load_policy({
            'name': 'taurusdb-backup-enabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'backup-policy-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    def test_filter_db_cluster_parameter_eq(self):
        """测试 db-cluster-parameter filter - 参数等于"""
        factory = self.replay_flight_data('taurusdb_filter_db_cluster_parameter')
        p = self.load_policy({
            'name': 'taurusdb-param-eq-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'db-cluster-parameter',
                'name': 'max_connections',
                'value': 500,
                'op': 'eq'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_db_cluster_parameter_lt(self):
        """测试 db-cluster-parameter filter - 参数小于"""
        factory = self.replay_flight_data('taurusdb_filter_db_cluster_parameter')
        p = self.load_policy({
            'name': 'taurusdb-param-lt-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'db-cluster-parameter',
                'name': 'max_connections',
                'value': 1000,
                'op': 'lt'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_db_cluster_parameter_gt(self):
        """测试 db-cluster-parameter filter - 参数大于"""
        factory = self.replay_flight_data('taurusdb_filter_db_cluster_parameter')
        p = self.load_policy({
            'name': 'taurusdb-param-gt-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'db-cluster-parameter',
                'name': 'max_connections',
                'value': 100,
                'op': 'gt'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_db_cluster_parameter_ne(self):
        """测试 db-cluster-parameter filter - 参数不等于"""
        factory = self.replay_flight_data('taurusdb_filter_db_cluster_parameter')
        p = self.load_policy({
            'name': 'taurusdb-param-ne-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'db-cluster-parameter',
                'name': 'max_connections',
                'value': 500,
                'op': 'ne'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    def test_filter_eip_exists(self):
        """测试 eip filter - 有弹性公网IP"""
        factory = self.replay_flight_data('taurusdb_filter_eip_exists')
        p = self.load_policy({
            'name': 'taurusdb-eip-exists-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'eip',
                'exists': True
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)
        self.assertTrue(len(resources[0].get('public_ips', [])) > 0)

    def test_filter_eip_not_exists(self):
        """测试 eip filter - 无弹性公网IP"""
        factory = self.replay_flight_data('taurusdb_filter_eip_not_exists')
        p = self.load_policy({
            'name': 'taurusdb-eip-not-exists-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'eip',
                'exists': False
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)
        self.assertEqual(resources[0].get('public_ips', []), [])

    # Huawei.TaurusDB.006 - Encrypted Backup
    def test_filter_encrypted_backup_disabled(self):
        """测试 encrypted-backup-disabled filter"""
        factory = self.replay_flight_data('taurusdb_filter_encrypted_backup_disabled')
        p = self.load_policy({
            'name': 'taurusdb-encrypted-backup-disabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'encrypted-backup-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_encrypted_backup_enabled(self):
        """测试 encrypted-backup-disabled filter - 已加密"""
        factory = self.replay_flight_data('taurusdb_filter_encrypted_backup_enabled')
        p = self.load_policy({
            'name': 'taurusdb-encrypted-backup-enabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'encrypted-backup-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    # Huawei.TaurusDB.007 - Audit Log
    def test_filter_audit_log_disabled(self):
        """测试 audit-log-disabled filter"""
        factory = self.replay_flight_data('taurusdb_filter_audit_log_disabled')
        p = self.load_policy({
            'name': 'taurusdb-audit-log-disabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'audit-log-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_audit_log_disabled_with_types(self):
        """测试 audit-log-disabled filter - 指定审计类型"""
        factory = self.replay_flight_data('taurusdb_filter_audit_log_with_types')
        p = self.load_policy({
            'name': 'taurusdb-audit-types-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'audit-log-disabled',
                'audit_types': ['INSERT', 'UPDATE', 'DELETE']
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_audit_log_enabled(self):
        """测试 audit-log-disabled filter - 已开启审计"""
        factory = self.replay_flight_data('taurusdb_filter_audit_log_enabled')
        p = self.load_policy({
            'name': 'taurusdb-audit-enabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'audit-log-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    def test_filter_lts_log_disabled(self):
        """测试 lts-log-disabled filter"""
        factory = self.replay_flight_data('taurusdb_filter_lts_log_disabled')
        p = self.load_policy({
            'name': 'taurusdb-lts-log-disabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'lts-log-disabled',
                'log_types': ['error_log', 'slow_log']
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_lts_log_enabled(self):
        """测试 lts-log-disabled filter - 已开启 LTS 日志"""
        factory = self.replay_flight_data('taurusdb_filter_lts_log_enabled')
        p = self.load_policy({
            'name': 'taurusdb-lts-log-enabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'lts-log-disabled',
                'log_types': ['error_log', 'slow_log']
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    # Huawei.TaurusDB.009 - Auto Upgrade
    def test_filter_auto_upgrade_disabled(self):
        """测试 auto-upgrade-disabled filter"""
        factory = self.replay_flight_data('taurusdb_filter_auto_upgrade_disabled')
        p = self.load_policy({
            'name': 'taurusdb-auto-upgrade-disabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'auto-upgrade-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_filter_auto_upgrade_enabled(self):
        """测试 auto-upgrade-disabled filter - 已开启自动升级"""
        factory = self.replay_flight_data('taurusdb_filter_auto_upgrade_enabled')
        p = self.load_policy({
            'name': 'taurusdb-auto-upgrade-enabled-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'auto-upgrade-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    # =========================
    # Action Tests
    # =========================

    def test_action_delete(self):
        """测试 delete action - 删除实例"""
        factory = self.replay_flight_data('taurusdb_action_delete')
        p = self.load_policy({
            'name': 'taurusdb-delete-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [{
                'type': 'delete'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_snapshot(self):
        """测试 snapshot action - 创建备份"""
        factory = self.replay_flight_data('taurusdb_action_snapshot')
        p = self.load_policy({
            'name': 'taurusdb-snapshot-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [{
                'type': 'snapshot',
                'name': 'test-backup-001'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_snapshot_auto_name(self):
        """测试 snapshot action - 自动生成备份名称"""
        factory = self.replay_flight_data('taurusdb_action_snapshot_auto')
        p = self.load_policy({
            'name': 'taurusdb-snapshot-auto-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [{
                'type': 'snapshot'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_retention(self):
        """测试 retention action - 设置保留周期"""
        factory = self.replay_flight_data('taurusdb_action_retention')
        p = self.load_policy({
            'name': 'taurusdb-retention-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'backup-policy-disabled'
            }],
            'actions': [{
                'type': 'retention',
                'days': 30
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_set_backup_policy(self):
        """测试 set-backup-policy action - 设置备份策略"""
        factory = self.replay_flight_data('taurusdb_action_set_backup_policy')
        p = self.load_policy({
            'name': 'taurusdb-set-backup-policy-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [{
                'type': 'set-backup-policy',
                'keep_days': 7,
                'start_time': '01:00-02:00',
                'period': '1,2,3,4,5,6,7'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_set_security_group(self):
        """测试 set-security-group action - 修改安全组"""
        factory = self.replay_flight_data('taurusdb_action_set_security_group')
        p = self.load_policy({
            'name': 'taurusdb-set-security-group-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [{
                'type': 'set-security-group',
                'security_group_id': '438d0abe-0616-47bc-9573-ee1ed51c7e44'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_update_port(self):
        """测试 update-port action - 修改端口"""
        factory = self.replay_flight_data('taurusdb_action_update_port')
        p = self.load_policy({
            'name': 'taurusdb-update-port-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [{
                'type': 'update-port',
                'port': 3307
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_enable_ssl(self):
        """测试 enable-ssl action - 开启 SSL"""
        factory = self.replay_flight_data('taurusdb_action_enable_ssl')
        p = self.load_policy({
            'name': 'taurusdb-enable-ssl-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'ssl-disabled'
            }],
            'actions': [{
                'type': 'enable-ssl'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_disable_ssl(self):
        """测试 disable-ssl action - 关闭 SSL"""
        factory = self.replay_flight_data('taurusdb_action_disable_ssl')
        p = self.load_policy({
            'name': 'taurusdb-disable-ssl-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'enable_ssl',
                'value': True
            }],
            'actions': [{
                'type': 'disable-ssl'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_attach_eip(self):
        """测试 attach-eip action - 绑定 EIP"""
        factory = self.replay_flight_data('taurusdb_action_attach_eip')
        p = self.load_policy({
            'name': 'taurusdb-attach-eip-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'eip',
                'exists': False
            }],
            'actions': [{
                'type': 'attach-eip',
                'public_ip': '1.178.45.199',
                'public_ip_id': '1bf25cb6-13ef-4a71-a85f-e4da190c016d'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_detach_eip(self):
        """测试 detach-eip action - 解绑 EIP"""
        factory = self.replay_flight_data('taurusdb_action_detach_eip')
        p = self.load_policy({
            'name': 'taurusdb-detach-eip-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'eip',
                'exists': True
            }],
            'actions': [{
                'type': 'detach-eip'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_restart(self):
        """测试 restart action - 重启实例"""
        factory = self.replay_flight_data('taurusdb_action_restart')
        p = self.load_policy({
            'name': 'taurusdb-restart-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [{
                'type': 'restart'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_update_instance_parameter(self):
        """测试 update-instance-parameter action - 更新参数"""
        factory = self.replay_flight_data('taurusdb_action_update_instance_parameter')
        p = self.load_policy({
            'name': 'taurusdb-update-param-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'db-cluster-parameter',
                'name': 'max_connections',
                'value': 500,
                'op': 'lt'
            }],
            'actions': [{
                'type': 'update-instance-parameter',
                'parameters': [
                    {'name': 'max_connections', 'value': '1000'}
                ]
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_update_instance_parameter_multi(self):
        """测试 update-instance-parameter action - 更新多个参数"""
        factory = self.replay_flight_data('taurusdb_action_update_instance_parameter_multi')
        p = self.load_policy({
            'name': 'taurusdb-update-param-multi-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [{
                'type': 'update-instance-parameter',
                'parameters': [
                    {'name': 'max_connections', 'value': '1000'},
                    {'name': 'connect_timeout', 'value': '10'}
                ]
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    # Huawei.TaurusDB.006 - Encrypted Backup Action
    def test_action_enable_encrypted_backup(self):
        """测试 enable-encrypted-backup action"""
        factory = self.replay_flight_data('taurusdb_action_enable_encrypted_backup')
        p = self.load_policy({
            'name': 'taurusdb-enable-encrypted-backup-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'encrypted-backup-disabled'
            }],
            'actions': [{
                'type': 'enable-encrypted-backup'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_enable_encrypted_backup_with_kms(self):
        """测试 enable-encrypted-backup action - 指定 KMS 密钥"""
        factory = self.replay_flight_data('taurusdb_action_enable_encrypted_backup_kms')
        p = self.load_policy({
            'name': 'taurusdb-enable-encrypted-backup-kms-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'encrypted-backup-disabled'
            }],
            'actions': [{
                'type': 'enable-encrypted-backup',
                'kms_key_id': 'kms-key-id-001'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    # Huawei.TaurusDB.007 - Audit Log Action
    def test_action_enable_audit_log(self):
        """测试 enable-audit-log action"""
        factory = self.replay_flight_data('taurusdb_action_enable_audit_log')
        p = self.load_policy({
            'name': 'taurusdb-enable-audit-log-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'audit-log-disabled'
            }],
            'actions': [{
                'type': 'enable-audit-log',
                'audit_types': ['INSERT', 'UPDATE', 'DELETE'],
                'keep_days': 30
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_enable_audit_log_default(self):
        """测试 enable-audit-log action - 使用默认参数"""
        factory = self.replay_flight_data('taurusdb_action_enable_audit_log_default')
        p = self.load_policy({
            'name': 'taurusdb-enable-audit-log-default-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'audit-log-disabled'
            }],
            'actions': [{
                'type': 'enable-audit-log'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    # Huawei.TaurusDB.009 - Upgrade Database Version Action
    def test_action_upgrade_database_version(self):
        """测试 upgrade-database-version action"""
        factory = self.replay_flight_data('taurusdb_action_upgrade_database_version')
        p = self.load_policy({
            'name': 'taurusdb-upgrade-version-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'auto-upgrade-disabled'
            }],
            'actions': [{
                'type': 'upgrade-database-version'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_upgrade_database_version_delayed(self):
        """测试 upgrade-database-version action - 延迟升级"""
        factory = self.replay_flight_data('taurusdb_action_upgrade_database_version_delayed')
        p = self.load_policy({
            'name': 'taurusdb-upgrade-version-delayed-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'auto-upgrade-disabled'
            }],
            'actions': [{
                'type': 'upgrade-database-version',
                'delay': True
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    # =========================
    # Combined Policy Tests
    # =========================

    def test_policy_ssl_compliance(self):
        """测试 SSL 加密合规策略 (Huawei.TaurusDB.004)"""
        factory = self.replay_flight_data('taurusdb_policy_ssl_compliance')
        p = self.load_policy({
            'name': 'taurusdb-ssl-compliance',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'ssl-disabled'
            }],
            'actions': [{
                'type': 'enable-ssl'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_policy_backup_encryption_compliance(self):
        """测试备份加密合规策略 (Huawei.TaurusDB.006)"""
        factory = self.replay_flight_data('taurusdb_policy_backup_encryption')
        p = self.load_policy({
            'name': 'taurusdb-backup-encryption-compliance',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'encrypted-backup-disabled'
            }],
            'actions': [{
                'type': 'enable-encrypted-backup'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_policy_logging_compliance(self):
        """测试日志合规策略 (Huawei.TaurusDB.007)"""
        factory = self.replay_flight_data('taurusdb_policy_logging_compliance')
        p = self.load_policy({
            'name': 'taurusdb-logging-compliance',
            'resource': 'huaweicloud.taurusdb',
            'filters': [
                {'type': 'audit-log-disabled'},
                {'type': 'lts-log-disabled', 'log_types': ['error_log', 'slow_log']}
            ],
            'actions': [{
                'type': 'enable-audit-log',
                'audit_types': ['INSERT', 'UPDATE', 'DELETE', 'SELECT'],
                'keep_days': 30
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_policy_upgrade_compliance(self):
        """测试版本升级合规策略 (Huawei.TaurusDB.009)"""
        factory = self.replay_flight_data('taurusdb_policy_upgrade_compliance')
        p = self.load_policy({
            'name': 'taurusdb-upgrade-compliance',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'auto-upgrade-disabled'
            }],
            'actions': [{
                'type': 'upgrade-database-version'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    # =========================
    # Edge Case Tests
    # =========================

    def test_filter_empty_resources(self):
        """测试空资源列表过滤"""
        factory = self.replay_flight_data('taurusdb_query_empty')
        p = self.load_policy({
            'name': 'taurusdb-empty-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'ssl-disabled'
            }]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 0)

    def test_filter_multiple_conditions(self):
        """测试多条件过滤"""
        factory = self.replay_flight_data('taurusdb_filter_multiple')
        p = self.load_policy({
            'name': 'taurusdb-multiple-filter-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [
                {'type': 'ssl-disabled'},
                {'type': 'backup-policy-disabled'},
                {'type': 'eip', 'exists': False}
            ]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)

    def test_action_chain(self):
        """测试 Action 链式执行"""
        factory = self.replay_flight_data('taurusdb_action_chain')
        p = self.load_policy({
            'name': 'taurusdb-action-chain-test',
            'resource': 'huaweicloud.taurusdb',
            'filters': [{
                'type': 'value',
                'key': 'id',
                'value': 'taurusdb-instance-id-001'
            }],
            'actions': [
                {'type': 'snapshot'},
                {'type': 'restart'}
            ]},
            session_factory=factory)
        resources = p.run()
        self.assertEqual(len(resources), 1)