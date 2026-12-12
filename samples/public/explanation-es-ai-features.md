# AI-powered features
AI is a core part of the Elastic platform. It augments features and helps you analyze your data more effectively. This page lists the AI-powered capabilities and features available to you in each solution, and provides links to more detailed information about each of them.
To learn about enabling and disabling these features in your deployment, refer to [Manage access to AI features](https://www.elastic.co/docs/explore-analyze/ai-features/manage-access-to-ai-assistant).
For pricing information, refer to [pricing](https://www.elastic.co/pricing).

## Requirements

- To use Elastic's AI-powered features, you need an appropriate subscription level or serverless feature tier. These vary by solution and feature. Refer to each feature's documentation to learn more.
- Most features require at least one working large language model (LLM). To learn about connecting to an LLM, refer to [Configure access to LLMs](https://www.elastic.co/docs/explore-analyze/ai-features/llm-guides/llm-connectors). Elastic Managed LLMs are available by default if your license supports it.

## Model selection and tested performance

Elastic publishes tested model ratings and recommendations for chat and connector-based generative AI features including Elastic Agent Builder, AI Assistant, and related workflows. Refer to:
- [Recommended models for Elastic Agent Builder](/docs/explore-analyze/ai-features/agent-builder/models#recommended-models): models that work well with Elastic Agent Builder.
- [LLM performance matrix for the Observability AI Assistant](https://www.elastic.co/docs/solutions/observability/ai/llm-performance-matrix): tested model ratings for the Observability AI Assistant.
- [LLM performance matrix for Elastic Security](https://www.elastic.co/docs/solutions/security/ai/large-language-model-performance-matrix): tested model ratings for Elastic Security AI-powered features.

Other AI capabilities on this page—such as Inference, NLP and embedding models, and search ranking—use different model types and evaluation criteria. Refer to each feature's documentation for model choice; Elastic doesn't publish consolidated LLM performance matrices for every platform feature.

## AI-powered features on the Elastic platform

The following AI-powered features are available across the Elastic platform. These are core Elasticsearch capabilities that you can use regardless of your chosen solution or project type.

### Elastic Inference

[Elastic Inference](https://www.elastic.co/docs/explore-analyze/elastic-inference) enables you to use machine learning models to perform operations such as text embedding or reranking on your data.
To learn more, refer to:
- [Elastic Inference Service (EIS)](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis):
  A managed service that runs inference without the need of deploying a model, or managing infrastructure and resources.
- [Elastic Managed LLMs](https://www.elastic.co/docs/reference/kibana/connectors-kibana/elastic-managed-llm):
  Built-in LLMs vetted for GenAI product features across the platform.
- [The inference API](https://www.elastic.co/docs/explore-analyze/elastic-inference/inference-api):
  This general-purpose API enables you to perform inference operations using EIS, your own models, or third-party services.

### Natural language processing models

Natural Language Processing (NLP) enables you to analyze natural language data and make predictions.  Elastic offers a range of [built-in NLP models](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-built-in-models) such as the Elastic-trained [ELSER](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-elser) or [Jina models](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-jina). You can also [deploy custom NLP models](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-overview).

### Vector search

[Vector search](https://www.elastic.co/docs/solutions/search/vector) uses embeddings and similarity matching to find related data in Elasticsearch. Machine learning models convert text, images, and other content into vectors. Use cases include recommendations, duplicate detection, fraud and anomaly detection, image similarity, and semantic search.
For direct control over embeddings, field types, and queries, implement dense or sparse vector search with [`dense_vector`](https://www.elastic.co/docs/solutions/search/vector/dense-vector) and [`sparse_vector`](https://www.elastic.co/docs/solutions/search/vector/sparse-vector) field types. Refer to [Vector search in Elasticsearch](https://www.elastic.co/docs/solutions/search/vector) for concepts, field types, and tutorials.

#### Semantic and hybrid search

When you want a managed workflow for text—embedding generation, field mapping, and similarity retrieval, use the [semantic search](https://www.elastic.co/docs/solutions/search/semantic-search) workflow. Start with the [`semantic_text`](https://www.elastic.co/docs/solutions/search/semantic-search/semantic-search-semantic-text) field type for the simplest setup.
[Hybrid search](https://www.elastic.co/docs/solutions/search/hybrid-search) combines full-text search with vector search in one request so results can match both exact terms and meaning.

### Semantic re-ranking

[Semantic re-ranking](https://www.elastic.co/docs/solutions/search/ranking/semantic-reranking) involves using ML models to reorder search results based on semantic similarity to queries, using models hosted in Elasticsearch or using third-party inference endpoints.

### Learning to Rank (LTR)

[Learning To Rank](https://www.elastic.co/docs/solutions/search/ranking/learning-to-rank-ltr) is an advanced feature that involves using trained ML models to build custom ranking functions for search. Best suited for use cases with substantial training data and requirements for highly customized relevance tuning.

### Automatic Import

[Automatic Import](https://www.elastic.co/docs/explore-analyze/ai-features/automatic-import) uses an LLM to help you build a custom Elastic integration from a data sample when no prebuilt integration exists for your source. It applies across solutions that use Elastic Agent and integrations, including Observability and Elastic Security.

## AI-powered features in the Elasticsearch solution/project type

The [Elasticsearch](https://www.elastic.co/docs/solutions/search) solution view (or project type in Serverless) includes certain AI-powered features beyond the core Elasticsearch capabilities available on the Elastic platform.

### Agent Builder

[Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/elastic-agent-builder) enables you to create AI agents that can interact with your Elasticsearch data, run queries, and provide intelligent responses. It provides a complete framework for building conversational AI experiences on top of your search infrastructure.

### AI assistant for Elasticsearch

<applies-to>Elastic Stack: Deprecated since 9.4, Elastic Stack: Generally available from 9.0 to 9.3</applies-to> <applies-to>Elastic Cloud Serverless: Unavailable</applies-to> [Elastic AI Assistant for Observability and Search](https://www.elastic.co/docs/solutions/observability/ai/observability-ai-assistant) helps you understand, analyze, and interact with your Elastic data throughout Kibana. It provides a chat interface where you can ask questions about the Elastic Stack and your data, and provides contextual insights throughout Kibana that explain errors and messages and suggest remediation steps. Use [Elastic Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/elastic-agent-builder) instead.

### Model Context Protocol (MCP) servers

Elastic offers two MCP server options for connecting agents to your Elasticsearch data. The Elastic Agent Builder MCP server is the recommended approach for Elasticsearch 9.2+ deployments and Serverless projects, offering access to built-in and custom tools. For older Elasticsearch versions without Elastic Agent Builder, you can use the `mcp-elasticsearch` server, which has a limited tool set.

#### Elastic Agent Builder MCP server

<applies-to>
  - Elastic Cloud Serverless: Generally available
  - Elastic Stack: Generally available since 9.3
  - Elastic Stack: Preview in 9.2
</applies-to>

Elastic 9.2+ deployments and Serverless projects provide an [Agent Builder MCP server endpoint](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/mcp-server) that exposes built-in and custom [tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools) you can use to power agentic workflows.
<applies-to>Elastic Stack: Generally available since 9.6</applies-to> <applies-to>Elastic Cloud Serverless: Generally available</applies-to> Some built-in tools aren't available through the MCP server. For details, refer to [Authentication and configuration](/docs/explore-analyze/ai-features/agent-builder/mcp-server#mcp-server-authentication).
<applies-to>Elastic Cloud Serverless: Generally available</applies-to> To connect Claude to the MCP server of an Elastic Cloud Serverless project, you can add the [Elastic Cloud Serverless connector for Claude](https://www.elastic.co/docs/explore-analyze/ai-features/claude-connector) from the Claude directory.

#### Elasticsearch MCP server

<applies-to>
  - Elastic Cloud Serverless: Deprecated
  - Elastic Stack: Deprecated since 9.2
</applies-to>

If you're running earlier versions of Elasticsearch without Agent Builder, you can use [elastic/mcp-server-elasticsearch](https://github.com/elastic/mcp-server-elasticsearch?tab=readme-ov-file#elasticsearch-mcp-server). This MCP server enables connecting agents to your Elasticsearch data and allows you to interact with your Elasticsearch indices through natural language conversations, though with a more limited tool set compared to the Agent Builder MCP server.

## AI-powered features in Observability

Observability's AI-powered features all require a [configured LLM](https://www.elastic.co/docs/explore-analyze/ai-features/llm-guides/llm-connectors). When you use one of these features, you can select any model that's configured in your environment. The model you select for one feature does not affect which model any other feature uses. For specific configuration instructions, refer to each feature's documentation. To find models that have been tested for the Observability AI Assistant, refer to the [LLM performance matrix for the Observability AI Assistant](https://www.elastic.co/docs/solutions/observability/ai/llm-performance-matrix).

### Agent Builder for Observability

<applies-to>Elastic Stack: Generally available since 9.4, Elastic Stack: Preview in 9.3</applies-to> <applies-to>Elastic Cloud Serverless: Generally available</applies-to> [Elastic Agent Builder](https://www.elastic.co/docs/solutions/observability/ai/agent-builder-observability) is the default AI chat experience in Observability. It includes built-in agents and tools for observability tasks, and lets you create custom agents and tools.

### AI assistant for Observability

<applies-to>Elastic Stack: Deprecated since 9.4, Elastic Stack: Generally available from 9.0 to 9.3</applies-to> <applies-to>Serverless Observability projects: Deprecated</applies-to> [Elastic AI Assistant for Observability and Search](https://www.elastic.co/docs/solutions/observability/ai/observability-ai-assistant) helps you understand, analyze, and interact with your Elastic data throughout Kibana. It provides a chat interface where you can ask questions about the Elastic Stack and your data, and provides [contextual insights](/docs/solutions/observability/ai/observability-ai-assistant#obs-ai-prompts) throughout Kibana that explain errors and messages and suggest remediation steps. Use [Elastic Agent Builder](https://www.elastic.co/docs/solutions/observability/ai/agent-builder-observability) instead.

### Streams

[Streams](https://www.elastic.co/docs/solutions/observability/streams/streams) is an AI-assisted centralized UI within Kibana that streamlines common tasks like extracting fields, setting data retention, and routing data. Streams leverages AI in the following features:
- [Grok processing](/docs/solutions/observability/streams/processors/grok#streams-grok-patterns): Use AI to generate grok patterns that extract meaningful fields from your data.
- [Partitioning](https://www.elastic.co/docs/solutions/observability/streams/organize-your-data): Use AI to suggest logical groupings and child streams based on your data when using wired streams.
- [Advanced settings](https://www.elastic.co/docs/solutions/observability/streams/advanced): Use AI to generate a [stream description](/docs/solutions/observability/streams/advanced#streams-advanced-description) and a [feature identification](/docs/solutions/observability/streams/advanced#streams-advanced-features) that other AI features use when generating suggestions.

### Automatic Import

[Automatic Import](https://www.elastic.co/docs/explore-analyze/ai-features/automatic-import) helps you ingest logs and events from sources that don’t have prebuilt Elastic integrations by generating a new integration from a sample of your data.

## AI-powered features in Elastic Security

Elastic Security's AI-powered features all require a [configured LLM](https://www.elastic.co/docs/explore-analyze/ai-features/llm-guides/llm-connectors). When you use one of these features, you can select any model that's configured in your environment. The model you select for one feature does not affect which model any other feature uses. For specific configuration instructions, refer to each feature's documentation. To find models that have been tested for Elastic Security use cases, refer to the [LLM performance matrix for Elastic Security](https://www.elastic.co/docs/solutions/security/ai/large-language-model-performance-matrix).

### Agent Builder for Elastic Security

<applies-to>Elastic Stack: Generally available since 9.4</applies-to> <applies-to>Elastic Cloud Serverless: Generally available</applies-to> [Elastic Agent Builder](https://www.elastic.co/docs/solutions/security/ai/agent-builder/agent-builder) is the default AI chat experience in Elastic Security. It includes built-in agents and skills for tasks such as alert triage, investigation, and threat hunting, and lets you create custom agents and tools.

### AI Assistant for Security

<applies-to>Elastic Stack: Deprecated since 9.6, Elastic Stack: Generally available from 9.0 to 9.5</applies-to> <applies-to>Elastic Cloud Serverless: Deprecated</applies-to> [Elastic AI Assistant for Security](https://www.elastic.co/docs/solutions/security/ai/ai-assistant) helps you with tasks such as alert investigation, incident response, and query generation throughout Elastic Security. It provides a chat interface where you can ask questions about the Elastic Stack and your data, and provides contextual insights that explain errors and messages and suggest remediation steps. Use [Elastic Agent Builder](https://www.elastic.co/docs/solutions/security/ai/agent-builder/agent-builder) instead.

### Attack Discovery

[Attack Discovery](https://www.elastic.co/docs/solutions/security/ai/attack-discovery) uses AI to triage your alerts and identify potential threats. Each "discovery" represents a potential attack and describes relationships among alerts to identify related users and hosts, map alerts to the MITRE ATT&CK matrix, and help identify threat actors.

### Automatic Migration

[Automatic Migration](https://www.elastic.co/docs/solutions/security/get-started/automatic-migration) uses AI to help you migrate Splunk assets to Elastic Security by translating them into the necessary format and adding them to your Elastic Security environment. It supports the following asset types:
- Splunk rules
- Splunk dashboards

### Automatic Import

[Automatic Import](https://www.elastic.co/docs/explore-analyze/ai-features/automatic-import) helps you ingest data from sources that do not have prebuilt Elastic integrations. It uses AI to parse a sample of the data you want to ingest, and creates a new integration specifically for that type of data.

### Automatic Troubleshooting

[Automatic troubleshooting](https://www.elastic.co/docs/solutions/security/manage-elastic-defend/automatic-troubleshooting) uses AI to help you identify and resolve issues that could prevent Elastic Defend from working as intended. It provides actionable insights into the following common problem areas:
- **Policy responses**: Detect warnings or failures in Elastic Defend’s integration policies.
- **Third-party antivirus (AV) software**: Identify installed third-party antivirus (AV) products that might conflict with Elastic Defend.

### Entity summary

<applies-to>
  - Elastic Cloud Serverless: Generally available
  - Elastic Stack: Generally available since 9.3
</applies-to>

[Entity summary](/docs/solutions/security/advanced-entity-analytics/view-entity-details#entity-summary), available in the entity details flyout, uses AI to generate a summary of a user's or host's security context. It aggregates information such as risk scores, asset criticality, vulnerabilities, and machine learning anomalies to provide a consolidated view of the entity's security posture. The summary helps you prioritize investigations and identify recommended next steps.

## AI agent skills

[AI agent skills for Elastic](https://www.elastic.co/docs/explore-analyze/ai-features/agent-skills) provides official, open-source skill packages that help AI coding agents perform Elastic-specific tasks. Skills are built on the Agent Skills open standard, and include guidance for tasks like working with Elasticsearch APIs, Kibana workflows, and Observability and Elastic Security use cases.
The recommended way to install these skills depends on your AI tool:
- **Claude**: Use the [Elastic plugin for Claude](https://www.elastic.co/docs/explore-analyze/ai-features/agent-plugins/claude-plugin).
- **Cursor**: Use the [Elastic plugin for Cursor](https://www.elastic.co/docs/explore-analyze/ai-features/agent-plugins/cursor-plugin).
- **Other agents**: [Install the skills directly](/docs/explore-analyze/ai-features/agent-skills#installation) from the elastic/agent-skills repository.

[Elastic plugins for AI agents](https://www.elastic.co/docs/explore-analyze/ai-features/agent-plugins) bundle agent skills with other Elastic components, such as a connection to the Elastic Docs MCP server, in a single installable unit.
