# Alerting and notifications

This page explains key features such as [alerting and anomaly detection](#alerting), [problem detection](#problem-detection), and [workflows](https://docs.dynatrace.com/latest/operate/workflows-overview.md) that help streamline alerting.
Dynatrace provides powerful alerting and notification tools to detect issues, identify root causes, and resolve problems.

[Dynatrace Intelligence](https://docs.dynatrace.com/latest/intelligence.md) groups related alert instances represented in Grail as [Davis events](https://docs.dynatrace.com/latest/reference/semantic-dictionary/davis.md#davis-events), into a [problem](https://docs.dynatrace.com/latest/intelligence/introduction-problems-app.md), and enriches each problem with impacted components, dependency context, and root cause analysis, so that you can identify the issue.
You can [trigger workflows](https://docs.dynatrace.com/latest/operate/trigger/event-trigger.md#problem-trigger) on relevant problems to notify teams or run automated remediation.

To minimize notification noise, use the [problem trigger](https://docs.dynatrace.com/latest/operate/trigger/event-trigger.md#problem-trigger) to send a notification or trigger an automation for each detected problem.
For advanced scenarios, use the [Davis event trigger](https://docs.dynatrace.com/latest/operate/trigger/event-trigger.md#davis-event-trigger) or the [event trigger](https://docs.dynatrace.com/latest/operate/trigger/event-trigger.md#event-trigger) to notify or automate on specific events or conditions.

Use [agentic workflows](https://docs.dynatrace.com/latest/intelligence/agentic-workflows.md) when you want [Dynatrace Intelligence](https://docs.dynatrace.com/latest/intelligence.md) to assess a situation and act for you, whether that means summarizing a problem, computing a score, or automatically triggering remediation based on that score.

<Gallery diagram>
  ![Diagram - The diagram shows how you can notify and automatically respond to problems by using workflows and auto-remediation.](https://brand.dynatrace.com/match/Color_mode/Light/Asset_ID/DGM-0148/)
</Gallery>

The diagram illustrates how [Dynatrace Intelligence](https://docs.dynatrace.com/latest/intelligence.md) detects and creates alerts, such as [health alerts](https://docs.dynatrace.com/latest/observe/infrastructure-and-operations.md#host-alerts), [OpenPipeline extraction rules](https://docs.dynatrace.com/latest/observe/logs/lma-use-cases/lma-alert-log-based-events.md), or [custom alerts](https://docs.dynatrace.com/latest/intelligence/event-analysis-and-correlation/custom-alerts.md) in your environment.
It then groups them into problems. The problem triggers two workflows when it meets the criteria.

For example, the triggers for a problem's severity or impact are these workflows:

- An agentic workflow that enables auto-remediation or [problem remediation](https://www.dynatrace.com/knowledge-base/problem-remediation) to resolve issues.
- A workflow to send a notification via [email](https://docs.dynatrace.com/latest/operate/workflows-tutorial-problems-email.md) or [Slack message](https://docs.dynatrace.com/latest/operate/workflows-tutorial-problems-slack.md).

![Diagram - The diagram shows how you can notify and automatically respond to specific alerts by using workflows and auto-remediation.](https://dt-cdn.net/images/20260316-workflows-alerts-2044-a01305fb79.png)

The diagram shows how you can react to alerts, such as [health alerts](https://docs.dynatrace.com/latest/observe/infrastructure-and-operations.md#host-alerts), [OpenPipeline extraction rules](https://docs.dynatrace.com/latest/observe/logs/lma-use-cases/lma-alert-log-based-events.md), or [custom alerts](https://docs.dynatrace.com/latest/intelligence/event-analysis-and-correlation/custom-alerts.md). In this example, two workflows are configured to trigger when an alert meets the criteria.

For example, the triggers for alert name or configuration ID are:

- A workflow to send an [email](https://docs.dynatrace.com/latest/operate/workflows-tutorial-problems-email.md) or a [Slack message](https://docs.dynatrace.com/latest/operate/workflows-tutorial-problems-slack.md).
- An agentic workflow that enables auto-remediation or [problem remediation](https://www.dynatrace.com/knowledge-base/problem-remediation) to resolve issues.

## Alerting

[Dynatrace Intelligence](https://docs.dynatrace.com/latest/intelligence.md) automatically detects anomalies in your environment, generates Davis events for individual issues, and groups them into problems. These problems provide a clear, contextual overview that allows faster root cause analysis and resolution.

### Automatic detection

Dynatrace uses AI-powered anomaly detection to continuously monitor your environment for deviations from normal behavior. This functionality helps identify issues such as:

- Performance bottlenecks
- Service downtime
- Unusual metric patterns or behaviors

You can adjust the sensitivity of anomaly detection to match your environment and reduce false positives or missed anomalies. For details, see [Adjust the sensitivity of anomaly detection](https://docs.dynatrace.com/latest/intelligence/adjust-sensitivity-anomaly-detection.md).

### Custom alerts

Custom alerts allow you to define conditions for monitoring specific metrics or thresholds. This flexibility lets you tailor notifications to your business needs.

Typical use cases include:

- Monitoring application-specific metrics that are critical to business operations
- Detecting log patterns or conditions that indicate potential risks
- Defining thresholds for metrics or events

You can configure custom alerts in the [<HubIcon appId='dynatrace.davis.anomalydetection' /> **Anomaly Detection**](https://docs.dynatrace.com/latest/intelligence/anomaly-detection-app.md) app, which gives you control over when and how alerts are triggered.

### Problem detection

Dynatrace correlates Davis events with contextual data to identify the root cause of issues. Detected problems are enriched with detailed information, including impacted services, dependency mappings, and root cause analysis.

This approach helps you:

- Quickly understand the scope and impact of an issue
- Prioritize problems based on severity and business impact
- Accelerate resolution by focusing on the critical root cause

The [<HubIcon appId='dynatrace.davis.problems' /> **Problems**](https://docs.dynatrace.com/latest/intelligence/introduction-problems-app.md) app provides a centralized view of all detected problems and supports efficient triage and investigation.

## Workflows for external notifications

Dynatrace uses workflows to send notifications to external tools. Workflows allow flexible configurations that ensure alerts are delivered to the right channels or trigger automated actions.

### Workflow trigger

The trigger defines when a workflow runs and sends a notification, for example, when a problem is detected.

- To minimize noise, use the [problem trigger](https://docs.dynatrace.com/latest/operate/trigger/event-trigger.md#problem-trigger) to send one notification for each detected problem.

- For advanced scenarios, use the [Davis event trigger](https://docs.dynatrace.com/latest/operate/trigger/event-trigger.md#davis-event-trigger) or the [generic event trigger](https://docs.dynatrace.com/latest/operate/trigger/event-trigger.md#event-trigger) to notify on specific events.

You can configure trigger conditions to control which problems or events generate notifications. We recommend filtering based on the following attributes:

- [Primary Grail fields](https://docs.dynatrace.com/latest/administer/tags.md)
- Security context
- Custom attributes

This approach ensures that you receive only relevant notifications.

### Integration with external systems via Workflows connectors

After configuring the trigger, define the workflow action that specifies where notifications are sent.

Dynatrace supports a wide range of integrations, including:

- Email
- Slack
- Microsoft Teams
- ServiceNow

For a complete list, see [Workflows](https://docs.dynatrace.com/latest/operate/workflows-overview.md).

### Simple workflows vs standard workflows

Dynatrace provides two workflow types to support different use cases: simple workflows and standard workflows.

#### Simple workflows

Simple workflows are designed for basic, single-task operations such as sending notifications. They're lightweight and don't consume workflow hours.

Examples include:

- Notifying on-call engineers about critical issues.
- Alerting teams to service downtime or performance problems.

#### Standard workflows

Standard workflows support advanced scenarios with multiple tasks, task conditions, and escalation rules. They're suited for complex environments and multi-step automation.

Examples include:

- Routing alerts to specific teams based on severity or issue type.
- Escalating unresolved issues to higher-level teams.
- Automating problem remediation processes.

## Related topics

- [Automated threat-alert triaging](https://docs.dynatrace.com/latest/secure/automated-threat-alert-triaging.md)
- [CSPM Notification Automation](https://docs.dynatrace.com/latest/secure/notification-automation.md)
- [Set up alerts based on events extracted from logs](https://docs.dynatrace.com/latest/observe/logs/lma-use-cases/lma-alert-log-based-events.md)
- [Set up custom alerts based on metrics extracted from logs](https://docs.dynatrace.com/latest/observe/logs/lma-use-cases/lma-alert-log-based-metrics.md)
