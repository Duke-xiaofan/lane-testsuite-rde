DEFAULT_PAGE_SIZE = 1000


class DspmService:
    """DSPM service: data security posture management (data stores, findings, rules, scanning)."""

    SERVICE = "dspm"

    def __init__(self, client):
        self._client = client

    # ------------------------------------------------------------------
    # reference data
    # ------------------------------------------------------------------
    def get_file_types(self, params=None):
        """Return supported file types; requires the filter params the API expects."""
        return self._client.request(self.SERVICE, "file_types/", params=params)

    def get_data_types(self, params=None):
        """Return the data types (sensitive data categories) used by rules."""
        return self._client.request(self.SERVICE, "data_types/", params=params)

    def get_regions(self, params=None):
        return self._client.request(self.SERVICE, "regions/", params=params)

    def iter_regions(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over regions."""
        return self._client.paginate(self.SERVICE, "regions/", params=params, page_size=page_size)

    def get_compl_type_subs(self, params=None):
        """Return compliance type substitutions (unpaginated list)."""
        return self._client.request(self.SERVICE, "compl_type_subs/", params=params)

    def get_maskings(self, params=None):
        """Return available masking configurations (unpaginated list)."""
        return self._client.request(self.SERVICE, "maskings/", params=params)

    def get_license_usages(self, params=None):
        """Return DSPM data-point quota consumption and rates."""
        return self._client.request(self.SERVICE, "license_usages/", params=params)

    # ------------------------------------------------------------------
    # findings
    # ------------------------------------------------------------------
    def get_findings(self, params=None):
        return self._client.request(self.SERVICE, "findings/", params=params)

    def iter_findings(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over findings."""
        return self._client.paginate(self.SERVICE, "findings/", params=params, page_size=page_size)

    def get_finding(self, finding_id):
        """``finding_id`` 为列表返回的 ``global_id``（数值 ``id`` 会返回 404）。"""
        return self._client.request(self.SERVICE, f"findings/{finding_id}/")

    def get_findings_by_region(self, params=None):
        """Group findings by region (aggregated list, not paginated)."""
        return self._client.request(self.SERVICE, "findings/list_by_region/", params=params)

    def get_findings_by_resource(self, params=None):
        """Group findings by resource (aggregated list, not paginated)."""
        return self._client.request(self.SERVICE, "findings/list_by_resource/", params=params)

    def get_findings_by_rule(self, params=None):
        """Group findings by rule (aggregated list, not paginated)."""
        return self._client.request(self.SERVICE, "findings/list_by_rule/", params=params)

    def get_findings_by_data_type(self, params=None):
        """Group findings by data type (aggregated list, not paginated)."""
        return self._client.request(self.SERVICE, "findings/list_by_data_type/", params=params)

    def get_findings_location_stat(self, params=None):
        return self._client.request(self.SERVICE, "findings/location_stat/", params=params)

    def get_findings_data_type_stat(self, params=None):
        return self._client.request(self.SERVICE, "findings/data_type_stat/", params=params)

    def get_findings_resource_stat(self, params=None):
        return self._client.request(self.SERVICE, "findings/resource_stat/", params=params)

    def get_findings_impact_phase(self, params=None):
        return self._client.request(self.SERVICE, "findings/impact_phase/", params=params)

    def get_findings_target_severity(self, params=None):
        """Return findings counted by target severity; requires the target params."""
        return self._client.request(self.SERVICE, "findings/target_severity/", params=params)

    def get_findings_target_rule_stat(self, params=None):
        """Return findings counted by target rule; requires the target params."""
        return self._client.request(self.SERVICE, "findings/target_rule_stat/", params=params)

    # ------------------------------------------------------------------
    # data stores
    # ------------------------------------------------------------------
    def get_data_stores(self, params=None):
        return self._client.request(self.SERVICE, "data_stores/", params=params)

    def iter_data_stores(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over data stores."""
        return self._client.paginate(
            self.SERVICE, "data_stores/", params=params, page_size=page_size
        )

    def get_data_stores_by_subscription(self, params=None):
        """Group data stores by subscription (aggregated list, not paginated)."""
        return self._client.request(
            self.SERVICE, "data_stores/list_by_subscription/", params=params
        )

    def get_data_stores_by_cloud_platform(self, params=None):
        """Group data stores by cloud platform (aggregated list, not paginated)."""
        return self._client.request(
            self.SERVICE, "data_stores/list_by_cloud_platform/", params=params
        )

    def get_data_store_findings(self, params=None):
        """Return findings summarised per data store (severities, counts, rules)."""
        return self._client.request(self.SERVICE, "data_stores/findings/", params=params)

    def get_match_dbs(self, params=None):
        """Return databases matched by the scan scope."""
        return self._client.request(self.SERVICE, "match_dbs/", params=params)

    def iter_match_dbs(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over matched databases."""
        return self._client.paginate(
            self.SERVICE, "match_dbs/", params=params, page_size=page_size
        )

    def get_match_buckets(self, params=None):
        """Return buckets matched by the scan scope."""
        return self._client.request(self.SERVICE, "match_buckets/", params=params)

    def iter_match_buckets(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over matched buckets."""
        return self._client.paginate(
            self.SERVICE, "match_buckets/", params=params, page_size=page_size
        )

    def get_schemas(self, params=None):
        return self._client.request(self.SERVICE, "schemas/", params=params)

    def iter_schemas(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over scanned schemas."""
        return self._client.paginate(self.SERVICE, "schemas/", params=params, page_size=page_size)

    # ------------------------------------------------------------------
    # rules
    # ------------------------------------------------------------------
    def get_rules(self, params=None):
        return self._client.request(self.SERVICE, "rules/", params=params)

    def iter_rules(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over DSPM rules."""
        return self._client.paginate(self.SERVICE, "rules/", params=params, page_size=page_size)

    def get_rule(self, rule_id):
        """``rule_id`` 为列表返回的数值型 ``id``；传 ``global_id`` 会返回 404。"""
        return self._client.request(self.SERVICE, f"rules/{rule_id}/")

    def create_rule(self, data):
        return self._client.request(self.SERVICE, "rules/", method="post", data=data)

    def patch_rule(self, rule_id, data):
        """``rule_id`` 同 :meth:`get_rule`，使用数值型 ``id``。"""
        return self._client.request(self.SERVICE, f"rules/{rule_id}/", method="patch", data=data)

    def delete_rule(self, rule_id):
        """``rule_id`` 同 :meth:`get_rule`，使用数值型 ``id``。"""
        return self._client.request(self.SERVICE, f"rules/{rule_id}/", method="delete")

    def publish_rules(self, data):
        """Publish one or more draft rules."""
        return self._client.request(self.SERVICE, "rules/publish/", method="post", data=data)

    def test_rules(self, data):
        """Test rule expressions against sample data before publishing."""
        return self._client.request(self.SERVICE, "rules/test/", method="post", data=data)

    def update_rule_data_label(self, rule_id, data):
        """``rule_id`` 同 :meth:`get_rule`，使用数值型 ``id``。"""
        return self._client.request(
            self.SERVICE, f"rules/{rule_id}/update_data_label/", method="post", data=data
        )

    def copy_rule(self, rule_id, data=None):
        """``rule_id`` 同 :meth:`get_rule`，使用数值型 ``id``。"""
        return self._client.request(
            self.SERVICE, f"rules/{rule_id}/copy/", method="post", data=data or {}
        )

    def online_rule(self, rule_id, data=None):
        """Bring a rule online (enable it for scanning); ``rule_id`` is the numeric ``id``."""
        return self._client.request(
            self.SERVICE, f"rules/{rule_id}/online/", method="post", data=data or {}
        )

    # ------------------------------------------------------------------
    # scanning
    # ------------------------------------------------------------------
    def get_scan_logs(self, params=None):
        return self._client.request(self.SERVICE, "scan_logs/", params=params)

    def iter_scan_logs(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over scan logs."""
        return self._client.paginate(
            self.SERVICE, "scan_logs/", params=params, page_size=page_size
        )

    def get_scans_over_time(self, params=None):
        return self._client.request(self.SERVICE, "scan_logs/scans_over_time/", params=params)

    def get_scan_coverage(self, params=None):
        """Return successful vs total scans for the coverage widget."""
        return self._client.request(self.SERVICE, "scan_logs/scan_coverage/", params=params)

    def get_top_failing_connectors(self, params=None):
        return self._client.request(
            self.SERVICE, "scan_logs/top_failing_connectors/", params=params
        )

    def get_scan_configs(self):
        """Return the DSPM scan configuration (single object)."""
        return self._client.request(self.SERVICE, "scan_configs/")

    def create_scan_config(self, data):
        return self._client.request(self.SERVICE, "scan_configs/", method="post", data=data)

    def update_scan_config_data_label(self, data):
        return self._client.request(
            self.SERVICE, "scan_configs/update_data_label/", method="post", data=data
        )

    # ------------------------------------------------------------------
    # browser
    # ------------------------------------------------------------------
    def get_file_browser(self, params=None):
        return self._client.request(self.SERVICE, "file_browser/", params=params)

    def iter_file_browser(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over browsable files."""
        return self._client.paginate(
            self.SERVICE, "file_browser/", params=params, page_size=page_size
        )

    def get_current_file_browser(self, params=None):
        """Return the current browsable path; requires the path params."""
        return self._client.request(self.SERVICE, "file_browser/current/", params=params)

    def get_data_browser(self, params=None):
        """Return browsable rows of a data store; requires the location params."""
        return self._client.request(self.SERVICE, "data_browser/", params=params)

    def get_data_browser_columns(self, params=None):
        """Return column metadata for a browsable data store."""
        return self._client.request(self.SERVICE, "data_browser/columns/", params=params)
