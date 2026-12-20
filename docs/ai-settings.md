# AI settings

[← All documentation](README.md)

The AI import does not use a fixed AI provider. It uses Home Assistant's [AI Task](https://www.home-assistant.io/integrations/ai_task/), so you decide which provider does which job. You could, for example, let one provider read images and another one read text.

Open **Settings > Devices & services > Recipe Library > Configure**. The form also holds the [preferred language](language-and-translation.md), the [shopping list](shopping-list.md) and the [Gemini key for YouTube videos](import-youtube.md). Choose an AI Task entity per job:

| Job | Meant for |
| --- | --- |
| Websites and text | recipes on web pages, in posts on social media and pasted text |
| Images and screenshots | screenshots and photos, for example of a cookbook page |

- **Empty field:** the preferred AI Task entity of Home Assistant is used (Settings > System > AI).
- **Change it any time:** open the form again. The choice is read when an import runs, so no restart or reload is needed.
- **Requirements:** entities for images have to accept attachments. The list shows every AI Task entity, an entity that cannot do a job is reported when it is used.
- **Where it is used:** *Websites and text* reads pasted text, the text of social media posts and pages without structured data, and does the [translation](language-and-translation.md). *Images and screenshots* reads pictures. YouTube links are not read by an AI Task entity: Gemini has to watch the video from its link, which needs a Gemini API key of its own, see [Import from YouTube](import-youtube.md). An old setting for **Videos** from an earlier version is ignored and removed the next time you save the form. A web page with structured recipe data never uses AI.
- **Without a choice:** if no AI Task entity is chosen and Home Assistant has no preferred one, nothing is sent and the card says that no AI is available.
- **Privacy:** an AI import sends the imported content (text, page text or picture) to the provider behind the entity you chose. If you use a cloud provider, that is your own account and its terms. The integration itself contacts nothing else.
