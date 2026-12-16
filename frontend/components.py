
import streamlit as st


ROUTE_LABELS = {
    "technical_qa": "Technical Q&A",
    "investigation": "Incident Investigation",
    "out_of_scope": "Out of Scope"
}


def render_evidence_ids(item):

    ids = item.get("evidence_ids", [])

    if ids:
        st.caption("Evidence: " + ", ".join(ids))


def render_citations(citations):

    if not citations:
        return

    with st.expander(
        f"Sources & Evidence ({len(citations)})"
    ):

        for index, citation in enumerate(
            citations, start=1
        ):

            source_type = citation.get(
                "source_type", "unknown"
            )

            evidence_id = (
                citation.get("evidence_id")
                or citation.get("chunk_id")
                or "Unknown"
            )

            if source_type == "application_log":

                st.markdown(
                    f"**{index}. Application log**"
                )

                st.caption(
                    f"Service: {citation.get('service', 'N/A')}"
                )

                st.caption(
                    citation.get("timestamp", "")
                )

                st.code(
                    citation.get("message", ""),
                    language="text"
                )

            else:

                st.markdown(
                    f"**{index}. "
                    f"{citation.get('title', 'Source')}**"
                )

                st.caption(
                    f"Source: {citation.get('source', 'N/A')}"
                )

                url = citation.get("url")

                if url and url.startswith(
                    ("https://", "http://")
                ):

                    st.link_button(
                        "View source",
                        url
                    )

            st.caption(f"Evidence ID: {evidence_id}")

            if citation.get("synthetic"):
                st.caption("Synthetic demonstration data")

            st.divider()


def render_investigation(report):

    st.markdown("### Investigation Report")

    col1, col2 = st.columns(2)

    col1.metric(
        "Severity",
        report.get("severity", "unknown").title()
    )

    col2.metric(
        "Evidence",
        report.get(
            "evidence_status", "unknown"
        ).title()
    )

    st.markdown("#### Incident Summary")

    st.write(
        report.get("incident_summary", "")
    )

    st.markdown("#### Likely Root Cause")

    root_cause = report.get("likely_root_cause")

    if root_cause:

        st.warning(
            root_cause.get("description", "")
        )

        st.caption(
            "Confidence: "
            + root_cause.get(
                "confidence", "unknown"
            ).title()
        )

        render_evidence_ids(root_cause)

    else:

        st.info(
            "Insufficient evidence to establish "
            "a likely root cause."
        )

    findings = report.get("observed_findings", [])

    if findings:

        st.markdown("#### Observed Findings")

        for finding in findings:

            st.write(
                "- " + finding.get("claim", "")
            )

            render_evidence_ids(finding)

    actions = report.get("recommended_actions", [])

    if actions:

        st.markdown("#### Recommended Actions")

        for index, action in enumerate(
            actions, start=1
        ):

            priority = action.get(
                "priority", "unknown"
            ).title()

            st.markdown(
                f"**{index}. {priority} priority**"
            )

            st.write(action.get("action", ""))

            render_evidence_ids(action)

    alternatives = report.get("alternative_causes", [])

    if alternatives:

        with st.expander("Alternative Causes"):

            for cause in alternatives:

                st.write(
                    cause.get("description", "")
                )

                st.caption(
                    "Confidence: "
                    + cause.get(
                        "confidence", "unknown"
                    )
                )

                render_evidence_ids(cause)

    missing = report.get("missing_information", [])

    if missing:

        with st.expander("Missing Information"):

            for item in missing:
                st.write("- " + item)

    limitations = report.get("limitations", [])

    if limitations:

        with st.expander("Limitations"):

            for item in limitations:
                st.write("- " + item)


def render_statistics(response):

    statistics = response.get("statistics", {})

    with st.expander("Execution Statistics"):

        latency = response.get("latency_ms", 0)

        st.metric(
            "Response time",
            f"{latency / 1000:.2f}s"
        )

        if response.get("route") == "investigation":

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Tool calls",
                statistics.get("tool_calls", 0)
            )

            col2.metric(
                "Iterations",
                statistics.get("iterations", 0)
            )

            col3.metric(
                "Logs retrieved",
                statistics.get("unique_logs", 0)
            )

        elif response.get("route") == "technical_qa":

            col1, col2 = st.columns(2)

            col1.metric(
                "Retrieval attempts",
                statistics.get("retrieval_attempts", 0)
            )

            col2.metric(
                "Corrective retries",
                statistics.get("retry_count", 0)
            )

        validation = response.get(
            "output_validation", {}
        )

        st.write(
            "Output validation:",
            validation.get("status", "unknown")
        )

        st.caption(
            "Request ID: "
            + response.get("request_id", "N/A")
        )

        st.json(statistics)


def render_response(response):

    route = response.get("route")

    st.caption(
        ROUTE_LABELS.get(route, "TraceMind")
    )

    report = response.get("investigation_report")

    if route == "investigation" and report:

        render_investigation(report)

    else:

        st.markdown(
            response.get("answer", "")
        )

    render_citations(
        response.get("citations", [])
    )

    render_statistics(response)
