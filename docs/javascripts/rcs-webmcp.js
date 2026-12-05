// SPDX-FileCopyrightText: 2026 Peder Klockmann (Zevarix)
// SPDX-License-Identifier: MIT OR Apache-2.0

const modelContext = document.modelContext ?? navigator.modelContext;

if (typeof modelContext?.registerTool === "function") {
  const guides = new Map([
    ["standards", "standards/"],
    ["adoption", "adoption/"],
    ["review", "review-guide/"],
    ["verification", "verification/assurance/"],
  ]);

  try {
    await modelContext.registerTool({
      name: "read_rcs_guide",
      description: "Read an official Rust Coding Standards guide in Markdown. Choose standards for the rule index, adoption for project setup, review for code review, or verification for testing guidance.",
      inputSchema: {
        type: "object",
        properties: {
          guide: {
            type: "string",
            description: "Identifier for the RCS guide to retrieve.",
            enum: [...guides.keys()],
          },
        },
        required: ["guide"],
        additionalProperties: false,
      },
      annotations: { readOnlyHint: true },
      async execute(input, { signal } = {}) {
        const path = guides.get(input?.guide);
        if (!path) {
          return { error: "Choose standards, adoption, review, or verification." };
        }

        const url = new URL(path, document.baseURI);
        try {
          const response = await fetch(new URL("index.md", url), {
            credentials: "omit",
            redirect: "error",
            signal,
          });
          if (response.ok) {
            return { url: url.href, markdown: await response.text() };
          }
        } catch {
          if (signal?.aborted) {
            return { error: "The guide request was cancelled." };
          }
        }
        return { error: "The guide could not be loaded.", url: url.href };
      },
    });
  } catch (error) {
    console.warn("RCS WebMCP registration failed", error);
  }
}
