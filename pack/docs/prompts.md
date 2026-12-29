## Try a change in the playground

https://docs.neatlogs.com/docs/experiments/playground

Run side-by-side comparisons across models or prompt revisions, inspect diffs, and measure latency and cost.

Use **improve → playground** for fast interactive iteration before opening a full experiment. Send one input across multiple models or prompt instructions, inspect answers side by side with **Diff**, and save winning instructions straight to a managed prompt.

The playground uses the AI provider keys configured under **Settings → Project → AI providers** (including organization keys inherited by your project). See [Model providers and keys](https://docs.neatlogs.com/docs/workspace/model-providers) if no models appear in the picker.

### Compare models and instructions side by side

1. **Choose Model A.** Open **improve → playground** (or click **Open in Playground** on any managed prompt) and pick a model from **Select model**.
2. **Write instructions and variables.** Enter system instructions and user turns, using `{{variable}}` placeholders anywhere inputs change between runs.
3. **Add side B (or more).** Click **+ Model** to add another column. By default **Sync prompt with others** keeps instructions shared so you isolate model differences; toggle the link button on a column to test divergent wording.
4. **Run the comparison.** Enter your test message in **Ask all models the same thing…** to execute every side in parallel, or run a single column on its own.
5. **Inspect metrics and Diff.** Under each output, neatlogs reports input/output tokens, total latency, time to first token (TTFT), and estimated model cost. Toggle **Diff** to highlight wording changes against side A.

### Configure model settings and tools

Open the settings button on any column to configure model parameters supported by that provider:

- **Reasoning effort** and **Verbosity** for reasoning models
- **Max tokens** and **Text format** (including structured outputs)
- **Tools** and **Tool choice** definitions to test function-calling behavior inline

### Promote a draft to Prompts or Experiments

- **Quick reuse:** Open the **…** menu on the winning column and select **Save as prompt** to commit it as a version under **improve → prompts**, then assign a label in [Manage prompts](https://docs.neatlogs.com/docs/experiments/prompts).
- **Pre-release proof:** Playground tests stay interactive and do not modify production telemetry. When a change is ready to validate against historical cases and detections before shipping, launch an A/B run in [Experiments (beta)](https://docs.neatlogs.com/docs/experiments).
- **Tuning an AI judge:** To test evaluator rubrics in the terminal against trace examples, run `neatlogs evaluators playground` ([`neatlogs evaluators` CLI](https://docs.neatlogs.com/cli/commands/evaluators)).

---

## Manage prompts

https://docs.neatlogs.com/docs/experiments/prompts

Version your prompts, compare revisions, promote environment labels, and fetch labeled versions in code.

neatlogs tracks every prompt revision under **improve → prompts**, lets you inspect diffs across versions, and routes production traffic safely using environment labels such as `production`, `staging`, or `development`.

### How prompts enter neatlogs

| Source | How versions are recorded |
| - | - |
| **Your traces** | When your app sends a model call, neatlogs captures the prompt under `{workflow}/{span_name}_prompt` and creates a new **Auto-imported** version whenever the wording changes. |
| **Playground** | Open **+ Prompt** in **improve → playground**, iterate on instructions or variables, then select **… → Save as prompt**. |
| **Langfuse import** | Select **Import** to bring existing prompts from a Langfuse workspace (EU, US, Japan, or HIPAA US). |
| **SDK or CLI** | Call `create_prompt` / `createPrompt` in code or run `neatlogs prompts create` in the CLI. |

To keep auto-imported prompts cleanly separated by workflow, pass `workflow_name` in `neatlogs.init()` or tag spans explicitly with [Prompt templates](https://docs.neatlogs.com/sdk/prompt-templates).

### Inspect versions and diffs

Select any prompt to inspect its **Properties** alongside its **Versions** timeline (newest first):

- Compare two revisions to see removed text in red and added wording in green, or select **Restore this version**.
- Select **Open in Playground** to test a version side by side across models or revised instructions.
- Organize prompts with free-form tags, comments, and changelogs.

### Label the version your app uses

Under **Properties**, select **Set label** to assign `production`, `staging`, `development`, or `archived`, or enter a **Custom label** (alphanumeric characters, `_`, and `-`, up to 50 characters).

Moving the `production` label opens **Request approval for production promotion** so a Project Admin or designated reviewer approves the change before live code fetches the updated revision.

### Fetch managed prompts in code

Once labeled, fetch the active revision from your Python or TypeScript application without redeploying:

#### Python

```python
import os
import neatlogs

neatlogs.init(api_key=os.environ["NEATLOGS_API_KEY"])

prompt = neatlogs.get_prompt("support-system-prompt", label="production")
messages = prompt.compile_messages({"question": "Where is my refund?"})
```

#### TypeScript

```typescript
import { getPrompt, init } from 'neatlogs';

await init({ apiKey: process.env.NEATLOGS_API_KEY! });

const prompt = await getPrompt('support-system-prompt', { label: 'production' });
const text = prompt.compile({ question: 'Where is my refund?' });
```

Reads are cached client-side for 60 seconds by default, or you can pin an immutable `version` (`version=3`). See [Prompt templates and managed prompts](https://docs.neatlogs.com/sdk/prompt-templates) for async helpers (`aget_prompt`) and direct `PromptClient` cache controls, or [neatlogs prompts](https://docs.neatlogs.com/cli/commands/prompts) for CLI automation.

### Permissions and boundaries

- **Project Member / Admin:** Can create, edit, tag, and assign non-production labels, or submit promotion approval requests.
- **Project Viewer:** Can inspect prompts, diffs, and comment threads cleanly without mutating versions.
- **Coding agents:** Can inspect history, diff revisions, and propose new versions (`neatlogs prompts create`, `neatlogs prompts diff`), while humans review and approve `production` label promotions.
