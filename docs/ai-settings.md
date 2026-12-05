# AI settings

[← All documentation](README.md)

The AI import does not use a fixed AI provider. It uses Home Assistant's [AI Task](https://www.home-assistant.io/integrations/ai_task/), so you decide which provider does which job. You could, for example, let one provider read videos and another one read images.

Open **Settings > Devices & services > Recipe Library > Configure**. The form also holds the [preferred language](language-and-translation.md) and the [shopping list](shopping-list.md). Choose an AI Task entity per job:

| Job | Meant for |
| --- | --- |
| Websites and text | recipes on web pages, in posts on social media and pasted text |
| Images and screenshots | screenshots and photos, for example of a cookbook page |
| Videos | recipes in YouTube videos (Google Gemini only) |

- **Empty field:** the preferred AI Task entity of Home Assistant is used (Settings > System > AI).
- **Change it any time:** open the form again. The choice is read when an import runs, so no restart or reload is needed.
- **Requirements:** entities for images have to accept attachments. The entity for videos has to belong to the Google Generative AI integration, because only Gemini can watch a YouTube video from its link. The list shows every AI Task entity, an entity that cannot do a job is reported when it is used.
- **Where it is used:** *Websites and text* reads pasted text, the text of social media posts and pages without structured data, and does the [translation](language-and-translation.md). *Images and screenshots* reads pictures. *Videos* is used for YouTube links, see [Import from YouTube](import-youtube.md). A web page with structured recipe data never uses AI.
- **Without a choice:** if no AI Task entity is chosen and Home Assistant has no preferred one, nothing is sent and the card says that no AI is available.
- **Privacy:** an AI import sends the imported content (text, page text or picture) to the provider behind the entity you chose. If you use a cloud provider, that is your own account and its terms. The integration itself contacts nothing else.
