DEFAULT_PAGE_SIZE = 1000


class ControlService:
    """Control service: security controls, issues, comments, reports and system config."""

    SERVICE = "control"

    def __init__(self, client):
        self._client = client

    # ------------------------------------------------------------------
    # controls
    # ------------------------------------------------------------------
    def get_controls(self, params=None):
        """Return controls, forwarding optional query filters to the API."""
        return self._client.request(self.SERVICE, "controls/", params=params)

    def iter_controls(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over controls."""
        return self._client.paginate(self.SERVICE, "controls/", params=params, page_size=page_size)

    def get_all_controls(self, params=None):
        """Return every control matching the filters (unpaginated endpoint)."""
        return self._client.request(self.SERVICE, "controls/all/", params=params)

    def get_control(self, control_id):
        return self._client.request(self.SERVICE, f"controls/{control_id}/")

    def create_control(self, data):
        return self._client.request(self.SERVICE, "controls/", method="post", data=data)

    def update_control(self, control_id, data):
        return self._client.request(
            self.SERVICE, f"controls/{control_id}/", method="patch", data=data
        )

    def delete_control(self, control_id):
        return self._client.request(self.SERVICE, f"controls/{control_id}/", method="delete")

    def update_controls_enabled(self, data):
        """Enable/disable several controls at once."""
        return self._client.request(
            self.SERVICE, "controls/update_enabled/", method="post", data=data
        )

    def run_control(self, control_id, data=None):
        """Trigger a single control run, optionally with run parameters."""
        return self._client.request(
            self.SERVICE, f"controls/{control_id}/run/", method="post", data=data or {}
        )

    def run_all_controls(self, data=None):
        """Trigger a run for every control."""
        return self._client.request(
            self.SERVICE, "controls/run_all/", method="post", data=data or {}
        )

    # ------------------------------------------------------------------
    # issues
    # ------------------------------------------------------------------
    def get_issues(self, params=None):
        return self._client.request(self.SERVICE, "issues/", params=params)

    def iter_issues(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        """Return a lazy, paginated iterator over issues."""
        return self._client.paginate(self.SERVICE, "issues/", params=params, page_size=page_size)

    def query_issues(self, params=None):
        return self._client.request(self.SERVICE, "issues/query/", params=params)

    def get_issue(self, issue_id):
        return self._client.request(self.SERVICE, f"issues/{issue_id}/")

    def patch_issue(self, issue_id, data):
        return self._client.request(
            self.SERVICE, f"issues/{issue_id}/patch/", method="patch", data=data
        )

    def ignore_issue(self, issue_id, data=None):
        return self._client.request(
            self.SERVICE, f"issues/{issue_id}/ignore/", method="post", data=data or {}
        )

    def get_issue_summary(self, params=None):
        return self._client.request(self.SERVICE, "issues/summary/", params=params)

    def get_issues_avg_age(self, params=None):
        return self._client.request(self.SERVICE, "issues/avg_age/", params=params)

    def get_issues_by_subscription(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        return self._client.paginate(
            self.SERVICE, "issues/list_by_subscription/", params=params, page_size=page_size
        )

    def get_issues_by_rule(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        return self._client.paginate(
            self.SERVICE, "issues/list_by_rule/", params=params, page_size=page_size
        )

    def get_issues_by_resource(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        return self._client.paginate(
            self.SERVICE, "issues/list_by_resource/", params=params, page_size=page_size
        )

    def get_issue_severity_count(self, params=None):
        return self._client.request(self.SERVICE, "issues/severity_issue_count/", params=params)

    def get_daily_trend_severity_issues(self, params=None):
        return self._client.request(
            self.SERVICE, "daily_issues/trend_severity_issues/", params=params
        )

    def get_trend_state_issues(self, params=None):
        return self._client.request(self.SERVICE, "trends/trend_state_issues/", params=params)

    # ------------------------------------------------------------------
    # comments
    # ------------------------------------------------------------------
    def get_comments(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        return self._client.paginate(self.SERVICE, "comments/", params=params, page_size=page_size)

    def create_comment(self, data):
        return self._client.request(self.SERVICE, "comments/", method="post", data=data)

    # ------------------------------------------------------------------
    # workflow filters
    # ------------------------------------------------------------------
    def query_workflow_filters(self, data):
        return self._client.request(self.SERVICE, "workflow_filters/", method="post", data=data)

    # ------------------------------------------------------------------
    # reports
    # ------------------------------------------------------------------
    def get_reports(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        return self._client.paginate(self.SERVICE, "reports/", params=params, page_size=page_size)

    def get_report(self, report_id):
        return self._client.request(self.SERVICE, f"reports/{report_id}/")

    def create_report(self, data):
        return self._client.request(self.SERVICE, "reports/", method="post", data=data)

    def update_report(self, report_id, data):
        return self._client.request(
            self.SERVICE, f"reports/{report_id}/", method="patch", data=data
        )

    def delete_report(self, report_id):
        return self._client.request(self.SERVICE, f"reports/{report_id}/", method="delete")

    def trigger_report(self, report_id, data=None):
        return self._client.request(
            self.SERVICE, f"reports/{report_id}/trigger/", method="post", data=data or {}
        )

    def download_report(self, report_id):
        """Download a generated report and return its raw bytes."""
        return self._client.download(self.SERVICE, f"reports/{report_id}/download/")

    # ------------------------------------------------------------------
    # events / system
    # ------------------------------------------------------------------
    def get_events(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        return self._client.paginate(self.SERVICE, "events/", params=params, page_size=page_size)

    def get_sys_act_logs(self, params=None, page_size=DEFAULT_PAGE_SIZE):
        return self._client.paginate(
            self.SERVICE, "sys_act_logs/", params=params, page_size=page_size
        )

    def get_sys_config(self):
        return self._client.request(self.SERVICE, "sys_config/")

    def patch_sys_config(self, data):
        return self._client.request(self.SERVICE, "sys_config/patch/", method="patch", data=data)
