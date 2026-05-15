# Copyright The Cloud Custodian Authors.
# SPDX-License-Identifier: Apache-2.0

"""
TaurusDB 资源适配器

TaurusDB 是华为云自研的分布式关系型数据库服务。
SDK 包名为 huaweicloudsdkgaussdb（历史命名），使用 GaussDBClient。
"""

import logging
from datetime import datetime, timedelta

from c7n.filters import Filter
from c7n.filters.core import OPERATORS, type_schema
from c7n.utils import local_session

from c7n_huaweicloud.actions.base import HuaweiCloudBaseAction
from c7n_huaweicloud.provider import resources
from c7n_huaweicloud.query import QueryResourceManager, TypeInfo

from huaweicloudsdkgaussdb.v3 import (
    DeleteGaussMySqlInstanceRequest,
    CreateGaussMySqlBackupRequest,
    MysqlCreateBackupRequest,
    UpdateGaussMySqlBackupPolicyRequest,
    MysqlUpdateBackupPolicyRequest,
    UpdateGaussMySqlInstanceSecurityGroupRequest,
    ModifySecurityGroupRequest,
    UpdateGaussMySqlInstancePortRequest,
    UpdateGaussMySqlInstanceEipRequest,
    CancelGaussMySqlInstanceEipRequest,
    UpdateInstanceConfigurationsRequest,
    UpdateInstanceConfigurationsRequestBody,
    ListInstanceConfigurationsRequest,
    ShowGaussMySqlBackupPolicyRequest,
    ShowGaussMySqlBackupListRequest,
    SwitchGaussMySqlInstanceSslRequest,
    SwitchSSLRequest,
    RestartGaussMySqlInstanceRequest,
    MysqlBackupPolicy,
    ModifyBackupEncryptStatusRequest,
    BackupEncryptRequest,
    DescribeBackupEncryptStatusRequest,
    SetAuditLogPolicyRequest,
    SetAuditLogPolicyRequestBody,
    ShowAuditLogPolicyRequest,
    ShowLtsConfigsRequest,
    UpgradeGaussMySqlInstanceDatabaseRequest,
    UpgradeDatabaseRequest,
    ShowGaussMySqlInstanceInfoRequest,
)
from huaweicloudsdkcore.exceptions import exceptions

log = logging.getLogger("custodian.huaweicloud.resources.taurusdb")


@resources.register('taurusdb')
class TaurusDB(QueryResourceManager):
    """TaurusDB 实例资源管理器

    使用 huaweicloudsdkgaussdb SDK（历史命名），调用 GaussDBClient 方法。

    :example:

    .. code-block:: yaml

        policies:
          - name: list-taurusdb-instances
            resource: huaweicloud.taurusdb
    """

    class resource_type(TypeInfo):
        service = 'gaussdb'
        enum_spec = ('list_gauss_my_sql_instances', 'instances', 'offset', 100)
        id = 'id'
        name = 'name'
        filter_name = 'id'
        filter_type = 'scalar'
        date = 'created'
        taggable = True
        tag_resource_type = 'gaussdb'
        config_resource_type = 'gaussdb::instance'


# ============== Filters ==============


@TaurusDB.filter_registry.register('ssl-disabled')
class SslDisabledFilter(Filter):
    """过滤未开启 SSL 加密的 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-ssl-disabled
            resource: huaweicloud.taurusdb
            filters:
              - type: ssl-disabled
    """

    schema = type_schema('ssl-disabled')

    def process(self, resources, event=None):
        matched = []
        for resource in resources:
            ssl_enabled = resource.get('enable_ssl', False)
            if not ssl_enabled:
                matched.append(resource)
        return matched


@TaurusDB.filter_registry.register('consecutive-snapshots')
class ConsecutiveSnapshotsFilter(Filter):
    """检查连续每日快照数量

    过滤出连续 N 天内每日都有快照的实例。

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-consecutive-backups
            resource: huaweicloud.taurusdb
            filters:
              - type: consecutive-snapshots
                days: 7
    """

    schema = type_schema(
        'consecutive-snapshots',
        days={'type': 'integer', 'minimum': 1, 'default': 7}
    )

    def process(self, resources, event=None):
        client = local_session(self.manager.session_factory).client('gaussdb')
        required_days = self.data.get('days', 7)
        matched_resources = []

        for resource in resources:
            instance_id = resource['id']
            try:
                request = ShowGaussMySqlBackupListRequest(
                    instance_id=instance_id,
                    backup_type='auto'
                )
                response = client.show_gauss_my_sql_backup_list(request)
                backups = response.backups or []

                if not backups:
                    continue

                backup_dates = set()
                for backup in backups:
                    if backup.created_at:
                        created_date = backup.created_at.split('T')[0]
                        backup_dates.add(created_date)

                today = datetime.now().date()
                consecutive_count = 0
                for i in range(required_days):
                    check_date = (today - timedelta(days=i)).strftime('%Y-%m-%d')
                    if check_date in backup_dates:
                        consecutive_count += 1

                if consecutive_count >= required_days:
                    matched_resources.append(resource)

            except exceptions.SdkException as e:
                log.error(
                    f"[filter]-[consecutive-snapshots] Failed to get backups for "
                    f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
                )

        return matched_resources


@TaurusDB.filter_registry.register('backup-policy-disabled')
class BackupPolicyDisabledFilter(Filter):
    """过滤未开启自动备份策略的 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-backup-disabled
            resource: huaweicloud.taurusdb
            filters:
              - type: backup-policy-disabled
    """

    schema = type_schema('backup-policy-disabled')

    def process(self, resources, event=None):
        client = local_session(self.manager.session_factory).client('gaussdb')
        matched_resources = []

        for resource in resources:
            instance_id = resource['id']
            try:
                request = ShowGaussMySqlBackupPolicyRequest(
                    instance_id=instance_id
                )
                response = client.show_gauss_my_sql_backup_policy(request)

                backup_policy = response.backup_policy
                if backup_policy and backup_policy.keep_days == 0:
                    matched_resources.append(resource)

            except exceptions.SdkException as e:
                log.error(
                    f"[filter]-[backup-policy-disabled] Failed to get backup policy for "
                    f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
                )
                matched_resources.append(resource)

        return matched_resources


@TaurusDB.filter_registry.register('db-cluster-parameter')
class DbClusterParameterFilter(Filter):
    """基于数据库集群参数配置过滤 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-max-connections-check
            resource: huaweicloud.taurusdb
            filters:
              - type: db-cluster-parameter
                name: max_connections
                value: 500
                op: lt
    """

    schema = type_schema(
        'db-cluster-parameter',
        required=['name'],
        name={'type': 'string'},
        value={'oneOf': [
            {'type': 'string'},
            {'type': 'integer'},
            {'type': 'boolean'}
        ]},
        op={'enum': list(OPERATORS.keys()), 'default': 'eq'}
    )

    def process(self, resources, event=None):
        client = local_session(self.manager.session_factory).client('gaussdb')
        param_name = self.data.get('name')
        param_value = self.data.get('value')
        op_name = self.data.get('op', 'eq')
        op = OPERATORS.get(op_name)

        matched_resources = []

        for resource in resources:
            instance_id = resource['id']
            try:
                request = ListInstanceConfigurationsRequest(
                    instance_id=instance_id
                )
                response = client.list_instance_configurations(request)

                found = False
                for param in response.data or []:
                    if param.name == param_name:
                        found = True
                        current_value = param.value

                        if param.type == 'integer':
                            try:
                                current_value = int(current_value)
                            except ValueError:
                                pass
                        elif param.type == 'boolean':
                            current_value = current_value.lower() == 'true'

                        if op(current_value, param_value):
                            matched_resources.append(resource)
                        break

                if not found:
                    log.debug(
                        f"[filter]-[db-cluster-parameter] TaurusDB instance "
                        f"{resource['name']} (ID: {instance_id}) "
                        f"does not have parameter {param_name}"
                    )

            except exceptions.SdkException as e:
                log.error(
                    f"[filter]-[db-cluster-parameter] Failed to get parameters for "
                    f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
                )

        return matched_resources


@TaurusDB.filter_registry.register('eip')
class EipFilter(Filter):
    """过滤有/无弹性公网IP的 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-with-eip
            resource: huaweicloud.taurusdb
            filters:
              - type: eip
                exists: true
    """

    schema = type_schema(
        'eip',
        exists={'type': 'boolean', 'default': True}
    )

    def process(self, resources, event=None):
        exists = self.data.get('exists', True)
        matched = []
        for resource in resources:
            has_eip = resource.get('public_ips') is not None and len(
                resource.get('public_ips', [])) > 0
            if has_eip == exists:
                matched.append(resource)
        return matched


# ============== Actions ==============


@TaurusDB.action_registry.register('delete')
class DeleteTaurusDBAction(HuaweiCloudBaseAction):
    """删除 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: delete-unused-taurusdb
            resource: huaweicloud.taurusdb
            filters:
              - type: value
                key: status
                value: FAILED
            actions:
              - type: delete
    """

    schema = type_schema('delete')

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']

        try:
            request = DeleteGaussMySqlInstanceRequest(
                instance_id=instance_id
            )
            response = client.delete_gauss_my_sql_instance(request)
            log.info(
                f"[action]-[delete] Deleted TaurusDB instance "
                f"{resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[delete] Failed to delete TaurusDB instance "
                f"{resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('snapshot')
class SnapshotTaurusDBAction(HuaweiCloudBaseAction):
    """为 TaurusDB 实例创建手动备份

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-create-backup
            resource: huaweicloud.taurusdb
            actions:
              - type: snapshot
                name: my-backup-name
    """

    schema = type_schema(
        'snapshot',
        name={'type': 'string'},
        description={'type': 'string'}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']

        backup_name = self.data.get('name')
        if not backup_name:
            backup_name = f"backup-{resource['name']}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        description = self.data.get('description', '')

        try:
            backup_request = MysqlCreateBackupRequest(
                instance_id=instance_id,
                name=backup_name,
                description=description if description else None
            )
            request = CreateGaussMySqlBackupRequest(
                body=backup_request
            )
            response = client.create_gauss_my_sql_backup(request)
            log.info(
                f"[action]-[snapshot] Created backup '{backup_name}' for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[snapshot] Failed to create backup for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('retention')
class RetentionTaurusDBAction(HuaweiCloudBaseAction):
    """设置 TaurusDB 实例备份保留周期

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-set-retention
            resource: huaweicloud.taurusdb
            filters:
              - type: backup-policy-disabled
            actions:
              - type: retention
                days: 30
    """

    schema = type_schema(
        'retention',
        required=['days'],
        days={'type': 'integer', 'minimum': 1, 'maximum': 732}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']
        keep_days = self.data['days']

        try:
            request = ShowGaussMySqlBackupPolicyRequest(
                instance_id=instance_id
            )
            current_policy = client.show_gauss_my_sql_backup_policy(request)

            backup_policy = MysqlBackupPolicy(
                keep_days=keep_days,
                start_time=current_policy.backup_policy.start_time if current_policy.backup_policy else None,
                period=current_policy.backup_policy.period if current_policy.backup_policy else None
            )

            update_request = MysqlUpdateBackupPolicyRequest(
                backup_policy=backup_policy
            )
            request = UpdateGaussMySqlBackupPolicyRequest(
                instance_id=instance_id,
                body=update_request
            )
            response = client.update_gauss_my_sql_backup_policy(request)
            log.info(
                f"[action]-[retention] Set backup retention to {keep_days} days for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[retention] Failed to set retention for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('set-backup-policy')
class SetBackupPolicyTaurusDBAction(HuaweiCloudBaseAction):
    """设置 TaurusDB 实例自动备份策略

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-set-backup-policy
            resource: huaweicloud.taurusdb
            actions:
              - type: set-backup-policy
                keep_days: 7
                start_time: "01:00-02:00"
                period: "1,2,3,4,5,6,7"
    """

    schema = type_schema(
        'set-backup-policy',
        required=['keep_days', 'start_time', 'period'],
        keep_days={'type': 'integer', 'minimum': 1, 'maximum': 732},
        start_time={'type': 'string'},
        period={'type': 'string'},
        retention_num_backup_level1={'type': 'integer'}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']

        keep_days = self.data['keep_days']
        start_time = self.data['start_time']
        period = self.data['period']
        retention_num_backup_level1 = self.data.get('retention_num_backup_level1')

        try:
            backup_policy = MysqlBackupPolicy(
                keep_days=keep_days,
                start_time=start_time,
                period=period
            )
            if retention_num_backup_level1:
                backup_policy.retention_num_backup_level1 = retention_num_backup_level1

            update_request = MysqlUpdateBackupPolicyRequest(
                backup_policy=backup_policy
            )
            request = UpdateGaussMySqlBackupPolicyRequest(
                instance_id=instance_id,
                body=update_request
            )
            response = client.update_gauss_my_sql_backup_policy(request)
            log.info(
                f"[action]-[set-backup-policy] Set backup policy for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): "
                f"keep_days={keep_days}, start_time={start_time}, period={period}"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[set-backup-policy] Failed to set backup policy for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('set-security-group')
class SetSecurityGroupTaurusDBAction(HuaweiCloudBaseAction):
    """修改 TaurusDB 实例的安全组

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-set-security-group
            resource: huaweicloud.taurusdb
            filters:
              - type: value
                key: name
                value: test-instance
            actions:
              - type: set-security-group
                security_group_id: 438d0abe-0616-47bc-9573-ee1ed51c7e44
    """

    schema = type_schema(
        'set-security-group',
        required=['security_group_id'],
        security_group_id={'type': 'string'}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']
        security_group_id = self.data['security_group_id']

        try:
            modify_request = ModifySecurityGroupRequest(
                security_group_id=security_group_id
            )
            request = UpdateGaussMySqlInstanceSecurityGroupRequest(
                instance_id=instance_id,
                body=modify_request
            )
            response = client.update_gauss_my_sql_instance_security_group(request)
            log.info(
                f"[action]-[set-security-group] Set security group to {security_group_id} for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[set-security-group] Failed to set security group for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('update-port')
class UpdatePortTaurusDBAction(HuaweiCloudBaseAction):
    """修改 TaurusDB 实例的数据库端口

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-update-port
            resource: huaweicloud.taurusdb
            actions:
              - type: update-port
                port: 3307
    """

    schema = type_schema(
        'update-port',
        required=['port'],
        port={'type': 'integer', 'minimum': 1, 'maximum': 65535}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']
        port = self.data['port']

        try:
            request = UpdateGaussMySqlInstancePortRequest(
                instance_id=instance_id,
                body={'port': port}
            )
            response = client.update_gauss_my_sql_instance_port(request)
            log.info(
                f"[action]-[update-port] Updated port to {port} for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[update-port] Failed to update port for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('enable-ssl')
class EnableSslTaurusDBAction(HuaweiCloudBaseAction):
    """开启 TaurusDB 实例 SSL 数据加密

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-enable-ssl
            resource: huaweicloud.taurusdb
            filters:
              - type: ssl-disabled
            actions:
              - type: enable-ssl
    """

    schema = type_schema('enable-ssl')

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']

        try:
            ssl_request = SwitchSSLRequest(ssl_option=True)
            request = SwitchGaussMySqlInstanceSslRequest(
                instance_id=instance_id,
                body=ssl_request
            )
            response = client.switch_gauss_my_sql_instance_ssl(request)
            log.info(
                f"[action]-[enable-ssl] Enabled SSL for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[enable-ssl] Failed to enable SSL for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('disable-ssl')
class DisableSslTaurusDBAction(HuaweiCloudBaseAction):
    """关闭 TaurusDB 实例 SSL 数据加密

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-disable-ssl
            resource: huaweicloud.taurusdb
            filters:
              - type: ssl-disabled
                exists: false
            actions:
              - type: disable-ssl
    """

    schema = type_schema('disable-ssl')

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']

        try:
            ssl_request = SwitchSSLRequest(ssl_option=False)
            request = SwitchGaussMySqlInstanceSslRequest(
                instance_id=instance_id,
                body=ssl_request
            )
            response = client.switch_gauss_my_sql_instance_ssl(request)
            log.info(
                f"[action]-[disable-ssl] Disabled SSL for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[disable-ssl] Failed to disable SSL for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('attach-eip')
class AttachEipTaurusDBAction(HuaweiCloudBaseAction):
    """绑定弹性公网IP到 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-attach-eip
            resource: huaweicloud.taurusdb
            filters:
              - type: eip
                exists: false
            actions:
              - type: attach-eip
                public_ip: "1.178.45.199"
                public_ip_id: "1bf25cb6-13ef-4a71-a85f-e4da190c016d"
    """

    schema = type_schema(
        'attach-eip',
        required=['public_ip', 'public_ip_id'],
        public_ip={'type': 'string'},
        public_ip_id={'type': 'string'}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']
        public_ip = self.data['public_ip']
        public_ip_id = self.data['public_ip_id']

        try:
            request = UpdateGaussMySqlInstanceEipRequest(
                instance_id=instance_id,
                body={
                    'public_ip': public_ip,
                    'public_ip_id': public_ip_id
                }
            )
            response = client.update_gauss_my_sql_instance_eip(request)
            log.info(
                f"[action]-[attach-eip] Attached EIP {public_ip} to "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[attach-eip] Failed to attach EIP for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('detach-eip')
class DetachEipTaurusDBAction(HuaweiCloudBaseAction):
    """解绑 TaurusDB 实例的弹性公网IP

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-detach-eip
            resource: huaweicloud.taurusdb
            filters:
              - type: eip
                exists: true
            actions:
              - type: detach-eip
    """

    schema = type_schema('detach-eip')

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']

        try:
            request = CancelGaussMySqlInstanceEipRequest(
                instance_id=instance_id
            )
            response = client.cancel_gauss_my_sql_instance_eip(request)
            log.info(
                f"[action]-[detach-eip] Detached EIP from "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[detach-eip] Failed to detach EIP for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('restart')
class RestartTaurusDBAction(HuaweiCloudBaseAction):
    """重启 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-restart
            resource: huaweicloud.taurusdb
            actions:
              - type: restart
    """

    schema = type_schema('restart')

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']

        try:
            request = RestartGaussMySqlInstanceRequest(
                instance_id=instance_id
            )
            response = client.restart_gauss_my_sql_instance(request)
            log.info(
                f"[action]-[restart] Restarted "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[restart] Failed to restart "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


@TaurusDB.action_registry.register('update-instance-parameter')
class UpdateInstanceParameterTaurusDBAction(HuaweiCloudBaseAction):
    """修改 TaurusDB 实例的参数配置

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-update-parameter
            resource: huaweicloud.taurusdb
            filters:
              - type: db-cluster-parameter
                name: max_connections
                value: 500
                op: lt
            actions:
              - type: update-instance-parameter
                parameters:
                  - name: max_connections
                    value: "1000"
    """

    schema = type_schema(
        'update-instance-parameter',
        required=['parameters'],
        parameters={'type': 'array', 'items': {
            'type': 'object',
            'properties': {
                'name': {'type': 'string'},
                'value': {'type': 'string'}
            },
            'required': ['name', 'value']
        }}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']
        parameters = self.data['parameters']

        try:
            param_values = {}
            for param in parameters:
                param_values[param['name']] = param['value']

            request_body = UpdateInstanceConfigurationsRequestBody(
                parameter_values=param_values
            )
            request = UpdateInstanceConfigurationsRequest(
                instance_id=instance_id,
                body=request_body
            )
            response = client.update_instance_configurations(request)
            log.info(
                f"[action]-[update-instance-parameter] Updated parameters for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {param_values}"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[update-instance-parameter] Failed to update parameters for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


# ============== Huawei.TaurusDB.006: Encrypted Backup ==============


@TaurusDB.filter_registry.register('encrypted-backup-disabled')
class EncryptedBackupDisabledFilter(Filter):
    """过滤未开启备份加密的 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-encrypted-backup-disabled
            resource: huaweicloud.taurusdb
            filters:
              - type: encrypted-backup-disabled
    """

    schema = type_schema('encrypted-backup-disabled')

    def process(self, resources, event=None):
        client = local_session(self.manager.session_factory).client('gaussdb')
        matched_resources = []

        for resource in resources:
            instance_id = resource['id']
            try:
                request = DescribeBackupEncryptStatusRequest(
                    instance_id=instance_id
                )
                response = client.describe_backup_encrypt_status(request)
                encryption_status = response.encryption_status
                if encryption_status != 'on':
                    matched_resources.append(resource)

            except exceptions.SdkException as e:
                log.error(
                    f"[filter]-[encrypted-backup-disabled] Failed to get backup encryption status for "
                    f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
                )

        return matched_resources


@TaurusDB.action_registry.register('enable-encrypted-backup')
class EnableEncryptedBackupAction(HuaweiCloudBaseAction):
    """开启 TaurusDB 实例备份加密

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-enable-encrypted-backup
            resource: huaweicloud.taurusdb
            filters:
              - type: encrypted-backup-disabled
            actions:
              - type: enable-encrypted-backup
    """

    schema = type_schema(
        'enable-encrypted-backup',
        kms_key_id={'type': 'string'}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']
        kms_key_id = self.data.get('kms_key_id')

        try:
            encrypt_request = BackupEncryptRequest(
                encryption_status='on',
                type='kms'
            )
            if kms_key_id:
                encrypt_request.kms_key_id = kms_key_id

            request = ModifyBackupEncryptStatusRequest(
                instance_id=instance_id,
                body=encrypt_request
            )
            response = client.modify_backup_encrypt_status(request)
            log.info(
                f"[action]-[enable-encrypted-backup] Enabled encrypted backup for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[enable-encrypted-backup] Failed to enable encrypted backup for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


# ============== Huawei.TaurusDB.007: Enable Logging (Audit, Error, Slow SQL) ==============


@TaurusDB.filter_registry.register('audit-log-disabled')
class AuditLogDisabledFilter(Filter):
    """过滤未开启审计日志的 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-audit-log-disabled
            resource: huaweicloud.taurusdb
            filters:
              - type: audit-log-disabled
                audit_types: ['INSERT', 'UPDATE', 'DELETE']
    """

    schema = type_schema(
        'audit-log-disabled',
        audit_types={'type': 'array', 'items': {'type': 'string'}}
    )

    def process(self, resources, event=None):
        client = local_session(self.manager.session_factory).client('gaussdb')
        required_audit_types = self.data.get('audit_types', [])
        matched_resources = []

        for resource in resources:
            instance_id = resource['id']
            try:
                request = ShowAuditLogPolicyRequest(
                    instance_id=instance_id
                )
                response = client.show_audit_log_policy(request)

                keep_days = response.keep_days
                if keep_days == 0:
                    matched_resources.append(resource)
                    continue

                current_audit_types = response.audit_types or []
                if required_audit_types:
                    missing_types = set(required_audit_types) - set(current_audit_types)
                    if missing_types:
                        matched_resources.append(resource)

            except exceptions.SdkException as e:
                log.error(
                    f"[filter]-[audit-log-disabled] Failed to get audit log policy for "
                    f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
                )

        return matched_resources


@TaurusDB.filter_registry.register('lts-log-disabled')
class LtsLogDisabledFilter(Filter):
    """过滤未开启 LTS 日志导出的 TaurusDB 实例

    检查是否开启了错误日志、慢 SQL 日志等导出到 LTS。

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-lts-log-disabled
            resource: huaweicloud.taurusdb
            filters:
              - type: lts-log-disabled
                log_types: ['error_log', 'slow_log']
    """

    schema = type_schema(
        'lts-log-disabled',
        log_types={'type': 'array', 'items': {'type': 'string'}}
    )

    def process(self, resources, event=None):
        client = local_session(self.manager.session_factory).client('gaussdb')
        required_log_types = self.data.get('log_types', ['error_log', 'slow_log'])
        matched_resources = []

        for resource in resources:
            instance_id = resource['id']
            try:
                request = ShowLtsConfigsRequest(
                    instance_id=instance_id
                )
                response = client.show_lts_configs(request)

                lts_configs = response.instance_lts_configs or []
                if not lts_configs:
                    matched_resources.append(resource)
                    continue

                instance_config = None
                for config in lts_configs:
                    if config.instance_id == instance_id:
                        instance_config = config
                        break

                if not instance_config:
                    matched_resources.append(resource)
                    continue

                enabled_log_types = set()
                for log_config in instance_config.lts_configs or []:
                    if log_config.enabled:
                        enabled_log_types.add(log_config.log_type)

                missing_types = set(required_log_types) - enabled_log_types
                if missing_types:
                    matched_resources.append(resource)

            except exceptions.SdkException as e:
                log.error(
                    f"[filter]-[lts-log-disabled] Failed to get LTS configs for "
                    f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
                )

        return matched_resources


@TaurusDB.action_registry.register('enable-audit-log')
class EnableAuditLogAction(HuaweiCloudBaseAction):
    """开启 TaurusDB 实例审计日志

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-enable-audit-log
            resource: huaweicloud.taurusdb
            filters:
              - type: audit-log-disabled
            actions:
              - type: enable-audit-log
                audit_types: ['INSERT', 'UPDATE', 'DELETE']
                keep_days: 30
    """

    schema = type_schema(
        'enable-audit-log',
        audit_types={'type': 'array', 'items': {'type': 'string'},
                     'default': ['INSERT', 'UPDATE', 'DELETE', 'SELECT']},
        keep_days={'type': 'integer', 'minimum': 1, 'default': 7},
        reserve_audit_logs={'type': 'boolean', 'default': True}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']

        audit_types = self.data.get('audit_types', ['INSERT', 'UPDATE', 'DELETE', 'SELECT'])
        keep_days = self.data.get('keep_days', 7)
        reserve_audit_logs = self.data.get('reserve_audit_logs', True)

        try:
            body = SetAuditLogPolicyRequestBody(
                audit_types=audit_types,
                keep_days=keep_days,
                reserve_audit_logs=reserve_audit_logs
            )
            request = SetAuditLogPolicyRequest(
                instance_id=instance_id,
                body=body
            )
            response = client.set_audit_log_policy(request)
            log.info(
                f"[action]-[enable-audit-log] Enabled audit log for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): "
                f"audit_types={audit_types}, keep_days={keep_days}"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[enable-audit-log] Failed to enable audit log for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise


# ============== Huawei.TaurusDB.009: Auto Minor Version Upgrade ==============


@TaurusDB.filter_registry.register('auto-upgrade-disabled')
class AutoUpgradeDisabledFilter(Filter):
    """过滤未开启自动小版本升级的 TaurusDB 实例

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-auto-upgrade-disabled
            resource: huaweicloud.taurusdb
            filters:
              - type: auto-upgrade-disabled
    """

    schema = type_schema('auto-upgrade-disabled')

    def process(self, resources, event=None):
        client = local_session(self.manager.session_factory).client('gaussdb')
        matched_resources = []

        for resource in resources:
            instance_id = resource['id']
            try:
                request = ShowGaussMySqlInstanceInfoRequest(
                    instance_id=instance_id
                )
                response = client.show_gauss_my_sql_instance_info(request)

                instance = response.instance
                if instance:
                    datastore = instance.datastore
                    if datastore:
                        auto_upgrade = getattr(datastore, 'auto_upgrade', None)
                        if auto_upgrade is None or auto_upgrade == 'false':
                            matched_resources.append(resource)

            except exceptions.SdkException as e:
                log.error(
                    f"[filter]-[auto-upgrade-disabled] Failed to get instance info for "
                    f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
                )

        return matched_resources


@TaurusDB.action_registry.register('upgrade-database-version')
class UpgradeDatabaseVersionAction(HuaweiCloudBaseAction):
    """升级 TaurusDB 实例数据库小版本

    :example:

    .. code-block:: yaml

        policies:
          - name: taurusdb-upgrade-version
            resource: huaweicloud.taurusdb
            filters:
              - type: auto-upgrade-disabled
            actions:
              - type: upgrade-database-version
    """

    schema = type_schema(
        'upgrade-database-version',
        delay={'type': 'boolean', 'default': False}
    )

    def perform_action(self, resource):
        client = self.manager.get_client()
        instance_id = resource['id']
        delay = self.data.get('delay', False)

        try:
            upgrade_request = UpgradeDatabaseRequest(
                delay=delay
            )
            request = UpgradeGaussMySqlInstanceDatabaseRequest(
                instance_id=instance_id,
                body=upgrade_request
            )
            response = client.upgrade_gauss_my_sql_instance_database(request)
            log.info(
                f"[action]-[upgrade-database-version] Upgraded database version for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id})"
            )
            return response
        except exceptions.ClientRequestException as e:
            log.error(
                f"[action]-[upgrade-database-version] Failed to upgrade database version for "
                f"TaurusDB instance {resource['name']} (ID: {instance_id}): {e}"
            )
            raise