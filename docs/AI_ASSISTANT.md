# AI Assistant user guide

Use the assistant to investigate a circuit, trace a connection, or test a change against a measured requirement. To follow the worked example below, use a build containing the assistant investigation changes from the experimental branch and configure ngspice in **Tools → Engine diagnostics and paths**.

| I want to… | Where to start |
| --- | --- |
| Explain a component or signal | Right-click the schematic selection and choose **Ask About This…**. |
| Understand a missed limit | Right-click the requirement in Results and choose **Ask About This…**. |
| Test an idea | From the answer, choose **Compare → Compare One Change…**. |
| Change the schematic | Select the parts or wire, then choose **Request a Change…**. |
| Build a fixture | Choose **Create a testbench** in the assistant. |
| Investigate layout or get help with a lesson | Use **Ask About This…** on a layout finding or **Ask Resisty…** in Student Hub. |

## Connect a model

Open **Tools → AI Assistant…** and choose **Set Up…**. Choose a provider and enter a text model ID or deployment name available to your account. To change it later, open **Options → Connection Settings…**. Studio remembers your model and endpoint on this computer. A key or access token entered in the dialog lasts for the current Studio session. The dialog also shows the environment variable you can set before starting Studio.

The **Request** tab summarizes the selected components, connections or saved run. Expand **Full request** to read the exact text, including any follow-up history. **Send** shares that text with the selected provider.

## Write project instructions

Save the circuit, then choose **Tools → Project Agent Instructions…**. Write
Markdown in the editor and choose **Save**. Studio writes `AGENTS.md` beside the
project file. You can also create or edit that file in a text editor. Projects in
the same folder share the file. Use a separate folder to give a project its own
instructions. Studio reads UTF-8 Markdown up to 16 KiB.

```markdown
# Design conventions

- Keep the input range at 0–1.8 V.
- Use catalog devices from the project's PDK.
- Report which saved test-plan cases passed, failed, or remain unchecked.
```

Studio includes the Markdown in **Full request** for circuit questions, edit
proposals, layout reviews, and testbench drafts. Reviewer previews include it
too. A scheduled review asks you to rearm it after the instructions change.
Project instructions guide agents within the same existing edit and review
permissions.

## Connect Codex or Claude Code

1. Open a saved project and choose **Tools → Local Agent Connection…**.
2. Choose **Start** and copy the endpoint and bearer token. The default endpoint
   is `http://127.0.0.1:8765/mcp`. The token lasts until you stop the connection
   or open a different project. The listener accepts connections from the same
   computer.
3. Configure your MCP client. For Codex, put the following in its
   `config.toml`, set `ICSTUDIO_MCP_TOKEN` to the displayed token in the
   environment that launches Codex, and restart the client.

   ```toml
   [mcp_servers.icstudio]
   url = "http://127.0.0.1:8765/mcp"
   bearer_token_env_var = "ICSTUDIO_MCP_TOKEN"
   ```

   For Claude Code, use the displayed endpoint and token in the following
   command. Update or re-add the server when you start a new Studio connection.

   ```text
   claude mcp add --transport http icstudio http://127.0.0.1:8765/mcp --header "Authorization: Bearer YOUR_TOKEN"
   ```

   [Codex MCP configuration](https://developers.openai.com/codex/mcp) ·
   [Claude Code MCP configuration](https://code.claude.com/docs/en/mcp)

4. Select a component or net in the schematic and ask the client to use
   IC Design Studio. For example, ask *“Read the project instructions and
   trace vout. Propose changing the selected resistor to 22 kΩ.”* Studio opens
   the same **Before / Proposed** review used by its built-in assistant.
   **Apply Changes** commits the edit and **Edit → Undo** reverses it.

Clients can read the active cell and project instructions, trace a hierarchical
net, open a review for a native schematic proposal, queue a saved interactive
test plan, and retrieve the resulting run measurements. A saved plan runs the
revision in the active editor when it is queued. Use a resumable campaign in
Studio for plans that exceed the interactive limit.

## Walk through a startup failure

1. Open a copy of the **first-pass** [GF180 Banba project](../examples/gf180-banba/README.md). In **Analysis → Simulation Explorer**, highlight **Banba power-on startup** and choose **Run selected setup**. When it finishes, open the saved run and find **Startup overshoot limit**.
2. Right-click that requirement, choose **Ask About This…**, and ask *“VREF settles near 0.6 V. Which startup check failed? Show where and suggest one experiment.”* The recorded reference passes the final-voltage window of 0.5–0.7 V at 0.59591 V. The same transient peaks at 2.71929 V against a 0.75 V ceiling. Use the values from your own run when comparing results. [Reference measurements](../examples/gf180-banba/validation.json)
3. In **Answer**, click the linked **Startup overshoot limit** reading. Studio opens the run and revision behind the link. For a supported minimum, maximum, or final-value expression, an X marker identifies the sample when it reproduces the recorded measurement. A waveform link opens the trace. A device link opens the saved device row. A hypothesis in the answer still needs a measurement or an experiment.
4. Choose **Follow connection… → Net · VREF**. Select a row in the viewer to highlight the connected object in its owning schematic. To inspect the startup subcircuit, choose **Instance · XDUT/XSTART**. The complete path distinguishes occurrences of a shared cell. Ask *“Which startup devices are connected here?”* The most recently followed connection appears under **Pinned connectivity** in **Full request**. You can also open a **Follow net** or **Follow instance** link offered in an answer. Opening a connection is local.
5. Choose **Compare → Compare One Change…**. For a repeatable trial, choose **Temperature (°C)** and change 27 to 85. Choose **Run Both**. This tests temperature sensitivity under the saved conditions. In **Answer**, read the original and proposed settings, the two measured outcomes, their statuses and the delta. Choose **Open waveform overlay** to compare the traces again after closing the trial. Ask *“Did temperature improve the peak, and did the final output still pass?”* Review **Full request** and choose **Send** to share the results.
6. Use **Keep Variant…** in the trial if you want a separate editable project. **Options → New Investigation** clears the conversation and attached comparison. The runs remain in simulation history.

### When evidence is missing

- **Unavailable evidence** means the answer cited an unknown reference. Open the saved run and choose its actual requirement or probe.
- **No matching saved waveform** means the measurement has no available trace for that expression. Read the recorded value and status. To investigate further, rerun with the relevant probe.
- **Follow connection…** uses the pinned schematic or the saved run's circuit. Select a complete path from its list if a suggested name cannot be found. The viewer reports omitted objects for large fan-outs.
- A comparison can finish with a failed or cancelled job. Read each run's state before interpreting its measurements. The latest comparison in this investigation is included with the next question.

## Ask about a lesson

In Student Hub, choose **Ask Resisty…** in **Quick check** or the **Lesson Guide**.
Resisty uses the same assistant with the selected knowledge check or task.
Edit the suggested question, review **Full request**, then choose **Send**.
The lesson request contains the authored lesson text, your question and recent
messages about that step. Ask for a hint, an explanation, or a measurement to
try. Open **Ask Resisty…** on another step to start a conversation about that step.

## Investigate a layout

Choose **Tools → AI Assistant… → Investigate physical layout**. The **Layout** tab also opens from a layout selection or a check result. Use it to inspect geometry, follow a signal, or review a repair locally. To ask your configured provider for an explanation, enter a question, inspect **Full request**, and choose **Send**.

- **Explain a finding.** Right-click a layout finding and choose **Ask About This…**, then **Inspect marker**. Studio shows the recorded rule and source. For its own width and spacing checks it highlights the two measured edges and shows the distance and minimum. A rectangular via and landing pad also show signed enclosure. Imported results show the evidence their report supplied.
- **Preview a width or spacing repair.** Select a finding in the assistant's **Finding** menu or right-click the marker in the layout. Choose **Preview width fix** or **Preview spacing fix**. The review names the shape, layer and net and shows the measured width or gap before and after the edit. Switch between **Overlay**, **Before** and **After**, or expand **Show exact coordinates and dimensions** to inspect the stored values in nanometres. The Student Hub width example moves one metal edge from 100 to 200 nm. The spacing example moves one route by 100 nm and keeps the opposing route in place.
- **Repair a finding from Magic.** After a SKY130A verification run, right-click a width or spacing row in **Checks** and open it in the assistant. Studio measures the same gap or line on the saved polygons and previews one checked edit at the limit used by the process deck. This covers the basic width and spacing rules of poly, local interconnect and metals 1 to 5. Other rules, findings inside placed cells and markers that touch several gaps stay for manual editing, with the reason shown. Run verification again after applying. Studio's own check does not replace the process deck.
- **Reconnect an open net.** Right-click an open net in **Checks**, from Studio's connection check or a Netgen comparison, and choose **Preview connection fix**. Studio proposes one route between the two closest facing pieces on a layer they share and goes around other nets. It is offered only when it joins those two groups and changes no other connection. The review also says if the net's port label no longer sits on metal, because LVS would still report that port. Opens that need a via, or a change of layer, stay for manual editing.
- Studio can widen an editable path or adjust a rectangular or Manhattan polygon edge. For spacing it can move one shape or retract a facing edge. It checks the proposed geometry, routing constraints, and conductor and terminal connections on a copy of the cell. If a verified single-shape edit is available, **Apply** commits the displayed change and **Edit → Undo** restores the original. Generated geometry and edits affecting multiple instances need review in their owning cells.

![Spacing repair review with the original and proposed edges, gap measurement and exact coordinates](screenshots/ai-layout-spacing-review.png)

- **Follow a signal or device.** Choose a net, then **Schematic** or **Layout** to select and frame its connected objects. The **Object** menu can take you to a particular component, terminal, footprint, or shape. Under **Saved evidence**, pick a matching voltage waveform, device current, or device operating point and choose **Open run**. Saved runs carry their original revision. From the waveform list or a device row in the saved run, **Follow in Layout Assistant…** returns to the design when the original revision is open.
- **Review a via repair.** In the Student Hub via-enclosure exercise, select the failing via and choose **Preview via fix**, or ask “Why does this via fail, and can you preview a fix?” The dashed outline shows the original cut and the solid outline shows the proposed position. The example has a 50 nm overhang. Moving the cut 0.15 µm to the left clears both enclosure findings. The review checks the whole cell for new findings and compares conductor and terminal groups. Choose **Apply via move** to accept, or **Cancel** to keep the existing drawing. **Edit → Undo** restores the original in one step. This repair covers a single editable rectangular cut on unambiguous rectangular landing pads in a cell with no parent layout instances. Foundry-deck verification remains a separate run.
- **Compare two routes.** Choose the two nets of a pair under **Net** and **Compare with**. Studio shows drawn path lengths and widths, rectangle dimensions, routing layers, via counts, and the length and via differences. Rectangles and polygons without a stored centerline contribute no estimated path length. When a matching saved extraction exists, choose it under **Saved evidence** to see available per-net R/C. Distributed results distinguish the sum of resistor segments, grounded capacitance and coupling capacitance. Lumped results supply grounded capacitance.
- **Share a comparison.** Choose **Pin comparison…**, enter a review comment, and save the project. A teammate can choose the **Pinned review** to see the original revision, measurements and available extraction data alongside current geometry. **Open pinned run** opens the original result when it is available on that computer.

![Via repair review showing a 0.15 µm move, the measured edges and the geometry checker results](screenshots/ai-layout-via-review.png)

## Try the RC example

### Change a selection

Select components or a wire in the schematic, then right-click the selection and choose **Request a Change…**. Shift-click to select several components. You can also choose **Change selected schematic** from **Tools → AI Assistant…**.

For example, select R1 and ask “Set R1 to 22 kΩ and add 10 pF from its output to ground.” **Send** opens a review when the provider returns a valid proposal. Switch between **Before** and **Proposed** to inspect the same area. With that control focused, you can also use the left and right arrow keys. Select a table row to highlight its component. Each row shows the original and proposed values or the new component and its terminal connections. **Exact Changes** shows the stored field differences, including any net label needed to attach a new part.

**Apply Changes** commits the entire preview in one undo step. **Discard** drops it. Closing the review lets you reopen it with **Review Changes…**. If the circuit revision changes, use **Options → Refresh Preview** to request a new proposal for the current selection.

The assistant can edit listed numeric component and source settings, including declared instance overrides. In Studio schematics it can also add a resistor, capacitor or inductor between selected scalar nets or ground. A wire selection supplies a connection point. A component selection also makes its editable fields available. Edits inside a shared cell definition affect its instances.

![Review of the RC schematic showing a resistor change from 10k to 22k and a new 10p output capacitor](screenshots/ai-schematic-change-review.png)

### Explain the circuit and build a testbench

1. Right-click R1 on the schematic and choose **Ask About This…**. Ask what sets the time constant. The **Request** tab shows the selected device and its pin connections. Choose **Send**, then enter a follow-up in **Question**.
2. Choose **Create a testbench**. Try “Run a transient analysis for 100 µs with a 200 ns step. Probe vin and vout and check that the final output is between 0 and 1.8 V.”
3. Inspect the schematic on the **Fixture** tab. Choose **Edit Fixture…** to adjust analysis settings, sources, loads, probes or measurement limits. If a draft identifies two possible outputs, click a highlighted pin or use the output selector in the editor.
4. Choose **Run Draft… → Run Draft** to simulate a temporary copy with ngspice. Inspect the waveform and measurements. **Save Testbench** adds the fixture to your design and **Edit → Undo** removes that addition in one step.

A circuit with exposed ports gets a fixture linked to the original circuit. Select a single subcircuit instance to target its circuit definition. For a simple, flat schematic with internal sources and no ports, Studio makes an editable snapshot for the fixture. Later edits to the original standalone circuit require a new snapshot. The preview identifies which form you are adding. Supported analyses are operating point, transient and AC. Fixtures can provide DC or pulse voltage sources, ground connections, resistive or capacitive loads, voltage probes and optional measurement limits.

![Visual fixture editor showing the RC circuit, transient duration and time step in dark appearance](screenshots/ai-fixture-editor.png)

## Explain a failure

Right-click a measured requirement in the results table, saved-run inspector or test-plan matrix and choose **Ask About This…**. You can also start from a waveform, an operating-point device, or a run in the simulation queue. **Explain failed run** lists interrupted jobs and completed runs that missed a measured requirement.

The **Answer** tab shows the recorded value, target and available operating conditions. **Waveform** opens the saved trace for that requirement. **Device…** opens the saved operating-point view. Under **Compare**, choose **Compare with Passing Run…** to overlay a compatible passing result for the same measurement definition. Both runs retain their own revision and condition labels.

Ask a follow-up such as “Did this also fail at room temperature?” The request includes matching recorded conditions and recent questions and answers. Attachments identify the circuit revision and selected evidence. They stay pinned as you navigate. Select an attachment’s × to remove it and clear the preceding conversation from subsequent requests. **Options → New Investigation** starts over from the current workspace.

This example uses the RC simulator's recorded maximum of 0.0997 V and a scripted assistant response.

![Compact inspector showing a one-volt requirement, its failed measurement at 85 °C, and waveform, device and comparison controls](screenshots/ai-investigation.png)

### Compare one change

Choose **Compare → Compare One Change…** from the answer. Review the parameter, baseline and proposed value, or enter your own. For a missing room-temperature run, choose **Temperature (°C)** and enter **27**. **Run Both** simulates the saved baseline and a copy with that one change. Compare their traces and the change in measured values. **Keep Variant…** saves the modified copy as a separate editable project. **Discard Variant** closes the comparison. Completed runs remain available in the simulation history.

## Keep an investigation with the project

Open **Tools → AI Assistant…**, then choose **Investigations…** for a circuit, schematic edit, or saved run. **Options → Project Investigations…** also opens the workspace. The header shows the pinned cell and revision. The **Investigations** tab lists the conversations saved for this project on this computer. Circuit questions, failed-run explanations and schematic edit investigations can be named. Completed question-and-answer turns and one-change comparisons are recorded automatically.

Choose **Text Size** to enlarge the workspace up to 200%. Studio remembers your choice when you reopen it. Use Tab to move between controls, Space to activate the focused button, and Escape to cancel a preview.

1. Right-click a failed measurement, choose **Ask About This…**, and ask what set its peak. In **Investigations**, choose **Name Investigation…** and enter a name such as *Banba startup at 85 °C*.
2. Use **Options → New Investigation** to try a different explanation. To return, select the saved name and choose **Resume**. The assistant restores the pinned circuit, selected run and requirement, recent conversation, and available experiment evidence. Keyboard focus returns to the Question field. The journal retains older turns. **Show exact history** reveals the original records. If a saved run has been removed, you can still inspect the recorded circuit snapshot.
3. To work on an alternative design, save the project file and choose **Create Design Branch…**. Studio checkpoints the working design and offers to switch to a Git branch based on the investigation’s pinned design. Save versions as you edit. Choose a second investigation and **Compare with Active** to inspect design differences and recorded experiments. **Branches and Merge…** opens Studio’s branch manager, including its merge review and conflict resolution. Resuming a conversation leaves branch switching as a separate action.

## Review a multi-step schematic change

Select the devices or wires that the proposal may use. Choose **Change selected schematic** in the assistant and request a complete change, for example “Add a startup NMOS between the selected output and ground. Drive its gate from a new bias net and attach a resistor from the selected supply to that net.”

Studio can declare a net, place a listed primitive, PDK symbol or subcircuit with an explicit connection for every pin, connect eligible selected pins, and change listed numeric parameters. The request preview shows the available symbols, terminals and nets for this selection. Rewiring a physically drawn wire requires the schematic editor. The **ERC** tab in the proposal compares Studio’s electrical-rule findings before and after the full change. Inspect the drawing, pin mappings, values and findings before applying. **Edit → Undo** reverses the full proposal in one step.

## Review a cell and trace a finding

In **Project Investigations → Cell Review**, choose **Review This Cell**. The report runs Studio ERC and layout DRC where geometry exists, lists saved measurement results for the pinned design, and identifies missing cases from applicable test plans. A completed simulation can still contain a failed requirement. An **Unchecked** condition identifies evidence you still need to collect.

Choose **Needs attention** to focus on failures and warnings, or **Unchecked** to see missing evidence. Select a measurement to read its value, limits and conditions. **Open Evidence** takes you to the saved run, requirement, or drawing marker when one exists. **Show exact finding** reveals the underlying record.

![Cell review of the Banba startup circuit showing a 2.72424 V peak, a 0.75 V upper limit, and the originating run](screenshots/ai-project-cell-review.png)

To review a design against a manual, choose **Attach Excerpt…**. Enter its name or URL, page or section, exact excerpt and device pin. Send the review to a background reviewer. An accepted document judgment records the quoted text, claim, pin and reviewer confidence separately from the deterministic checks. A missing or unmatched quote leaves that document check unchecked.

## Run a reusable engineering procedure

Open the bundled GF180 Banba project and choose **Project Investigations → Procedures → Characterize voltage reference**. The default selection includes saved setups and test plans associated with the pinned circuit or a shared subcircuit.

1. Inspect the selected tests. Set **Output voltage net** to `VREF` and **Supply current source** to the source instance used by the supply sweep, `VDD` in the example.
2. Choose **Review Runs…** to see the pinned revision and the number of cases per test. **Queue Runs** starts them in Simulation Explorer. The results page shows how many cases have finished.
3. Return to **View Results** for per-run conditions, output extrema and final value, available supply current, DC endpoint line sensitivity, and endpoint temperature drift across matching plan cases. Each test identifies its saved simulation. **Show exact results** reveals the recorded data. An absent trace or operating current is marked unchecked. Endpoint drift and line sensitivity use the displayed endpoints.
4. Choose **Back to Setup**, adjust the selected steps or signals, and choose **Save Procedure As…** to reuse them in this project. If a saved setup or plan changes, inspect the new definition and reselect it. An assistant reply can also open a named procedure for preview.

## Delegate or schedule a review

In **Reviewers**, select a configured connection for **Layout reviewer**, **Simulation reviewer**, or both. The layout reviewer receives ERC and layout findings. The simulation reviewer receives run, measurement and coverage evidence. Enter the question and optionally include the last reviewers’ answers. **Review Requests…** shows the recipients, models, endpoints and revision. **Show exact requests** expands the text that will be sent. Choose **Send to Reviewers** to start or press Escape to cancel. Results return to the originating investigation even if you have switched to another one. **Cancel Review** stops its active requests.

Use **Set Up Routine…** to review after a simulation, hourly while Studio is open, or on a local webhook. The preview identifies the approved revision and recipients. A changed design or reviewer destination requires a new preview. Reopen the assistant on the project to restore an armed routine after restarting Studio. **Stop Routine** stops future triggers.

For **Webhook**, select **Show local webhook credentials** in the originating investigation to display a local POST address and bearer credential for the current listener. Send an HTTP POST to that address with the displayed Authorization header from the same computer. Reopening the listener issues a new credential. To receive a completion alert on a phone, enter an HTTPS notification topic that accepts plain-text POSTs and is connected to your phone. Studio sends the reviewer roles and completion states. The journal records whether the notification endpoint accepted delivery.

## Connections

| Provider | What to enter |
| --- | --- |
| OpenAI, Anthropic Claude, Google Gemini, Meta, xAI Grok, Mistral, Cohere, DeepSeek | A text model ID and API key for the selected provider. |
| Moonshot Kimi, Z.ai GLM, Baidu Qianfan, NVIDIA, Groq, Perplexity | A model ID from the selected service and its API key. Perplexity uses Agent API model IDs. |
| Alibaba Qwen | Your workspace's regional API base ending in `/compatible-mode/v1`, its key and model ID. |
| Microsoft Azure OpenAI | Your resource URL ending in `/openai/v1`, deployment name and resource API key. |
| Amazon Bedrock | The regional Bedrock runtime URL, model or inference profile ID and a Bedrock bearer API key. Use a model that supports Converse. |
| Google Cloud Vertex AI | The Gemini model collection URL ending in `/v1/projects/PROJECT/locations/LOCATION/publishers/google/models`, publisher model ID and a current OAuth access token. The global host is `aiplatform.googleapis.com`. Regional hosts begin with `LOCATION-aiplatform`. |
| Ollama | Start the local server and enter an installed text model ID. Studio defaults to `http://127.0.0.1:11434/v1`. This also works with locally installed Llama models. |
| OpenAI-compatible endpoint | Enter the server's API base URL, chat model ID and optional key. HTTPS is required for remote hosts. HTTP is supported on loopback. |

Provider setup references include [OpenAI](https://developers.openai.com/api/docs/quickstart), [Claude](https://platform.claude.com/docs/en/api/messages/create), [Gemini](https://ai.google.dev/gemini-api/docs/openai), [Meta](https://dev.meta.ai/docs/cookbook/quickstart-chat-completions), [Perplexity](https://docs.perplexity.ai/docs/agent-api/models), [Qwen](https://www.alibabacloud.com/help/en/model-studio/compatibility-of-openai-with-dashscope), [Azure](https://learn.microsoft.com/en-us/rest/api/aifoundry/azureopenai/chat), [Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys-use.html), [Vertex AI](https://cloud.google.com/vertex-ai/generative-ai/docs/start/gcp-auth) and [Ollama](https://docs.ollama.com/api/openai-compatibility).

The inspector uses grouped commands, contextual actions, keyboard-accessible controls and an explicit review step before making design changes. The interface follows Apple's guidance on [menus](https://developer.apple.com/design/human-interface-guidelines/menus), [context menus](https://developer.apple.com/design/human-interface-guidelines/context-menus), [panels](https://developer.apple.com/design/human-interface-guidelines/panels) and [generative AI](https://developer.apple.com/design/human-interface-guidelines/generative-ai). The design also draws on the component-linked conversation and visual change review in [Backplane's CAD workspace](https://github.com/BackplaneWorks/Backplane#cad).

The desktop tests use a local HTTP service for provider responses and real Studio simulation jobs for draft and comparison results. They exercise saved-revision navigation, follow-up questions, output selection, fixture edits, cancellation, separate variant projects and undo. Adapter tests cover the request and response formats for every listed connection. These checks support UX-02, UX-10 and EXP-01.
