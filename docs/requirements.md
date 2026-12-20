# Requirements and dependencies

[← All documentation](README.md)

- **Other cards or custom integrations: none.** No HACS frontend card, no `card-mod`, no extra dashboard resource.
- **Home Assistant components:** `frontend`, `http` and `websocket_api`. They are part of every standard installation and are set up automatically.
- **AI provider (optional, only for the AI import and the translation):** an integration that offers an AI Task entity, for example OpenAI, Google Gemini, Anthropic or Ollama. For pictures the entity has to accept attachments. YouTube videos do not use an AI Task entity. The library itself, photos, categories and the import of pages with structured recipe data do not need it. See [AI settings](ai-settings.md).
- **To-do list (optional, only for the shopping list):** any to-do entity of Home Assistant that can add items, for example from the *Shopping list*, *Local To-do*, *Todoist* or *Google Tasks* integration. Home Assistant's own `todo` component is used for it, which is set up by every to-do integration. The settings only offer to-do lists that can add items. See [Shopping list](shopping-list.md).
- **Gemini API key (optional, only for YouTube videos):** your own key from Google AI Studio, saved in the settings of Recipe Library. No other integration is needed, in particular not *Google Generative AI*. See [Import from YouTube](import-youtube.md).
- **Python packages:** none.
- **Network access:** only when you import: Home Assistant then loads the web page you entered (and its photo), or the thumbnail of a YouTube video, or the embedding data and preview of a social media post (and its thumbnail). If an AI reads something, that content goes to the provider of the AI Task entity you chose, see [AI settings](ai-settings.md). For a YouTube video, Home Assistant also loads the watch page of the video (for its description) and sends the video address, the description, the prompt and your key to `generativelanguage.googleapis.com`; Google loads the video itself. Nothing else is contacted, and there is no telemetry. See [Import from a web page](import-web.md), [Import from YouTube](import-youtube.md) and [Import from social media](import-social.md).
- **Home Assistant version:** 2025.8 or newer. Tested with 2025.8, 2026.2 and 2026.12.
- **The icon:** the integration brings its own icon in the folder `brand`. Home Assistant 2026.3 and newer
  show it in the integrations list, older versions show a placeholder. Nothing else is affected.
