# Language and translation

[← All documentation](README.md)

<p align="center"><img src="images/translate.png" alt="The card offers to translate a recipe in another language" width="320"></p>

Recipes you import are often in another language than the one you read and cook in. The integration can translate them into your preferred language, **but only after you confirm it**.

- **Preferred language:** choose it under **Settings > Devices & services > Recipe Library > Configure**. If you leave it empty, the language of Home Assistant is used (Settings > System > General). The choice is read when an import runs, so no restart or reload is needed.
- **When the question comes:** after an import (web page, YouTube video, social media post, text or photo), if the language of the recipe is known, differs from the preferred language and an AI is available. The card then asks **Translate the recipe?** and names both languages. **Keep original** is the safe answer (it has the focus, and Escape means the same). **Nothing is translated, and nothing is sent for it, before you tap Translate.**
- **How the language is found:** for pages with structured recipe data it is the language the recipe data names (`inLanguage`), else the `lang` of the page, else its Open Graph locale or `Content-Language` meta tag. If a page names none, no question is asked. For everything an AI reads (text, pictures, pages without structured data, posts and videos) the AI also says which language the source is written in, and an unclear answer means no question. The integration never guesses the language from the words itself. Pages are also asked for in your preferred language, so many sites send that version anyway.
- **What is translated:** the title, time, servings, notes and every ingredient and step. Amounts and units are not converted. The number of ingredients and steps has to stay the same, a translation that loses or invents some is rejected and the original is kept. The source, the photo and the categories are not touched.
- **What is sent:** the text of the recipe, to the provider behind the AI Task entity for *Websites and text* (the preferred one of Home Assistant if that field is empty), see [AI settings](ai-settings.md). It is one more request to that provider, and the card says so in the question.
- **Result:** the translation opens in the edit form like any import, with a note that an AI translated it. An AI can make mistakes, so please check it. **Nothing is saved until you press Save.**
- **If it fails:** the question stays open with the reason. You can try again or keep the original.
- **Without an AI:** if no AI is available, no question is asked and the recipe stays as it is.
- **Not covered:** recipes you type or edit yourself and recipes that are already saved are never translated.
