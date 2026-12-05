# Import from text or a photo

[← All documentation](README.md)

Tap **+**, choose **Text or photo**, then paste the recipe text, choose a photo or a screenshot, or both, and tap **Read recipe**. An AI reads it and the recipe opens in the edit form, marked as read by an AI. **Nothing is saved until you press Save.** An AI can misread amounts, units and steps, so please check the draft.

Typical uses: a caption copied from social media, a recipe from a messaging app, a screenshot of a recipe, a photo of a cookbook page or a handwritten card. With both text and a picture, the text is passed on as a note to the picture, for example *page 12, serves four*.

- **Language:** the recipe stays in the language of the source. If it differs from your preferred language, the card asks whether to translate it, see [Language and translation](language-and-translation.md).
- **What is sent:** your text and the picture, nothing else, to the provider behind the AI Task entity for this job (see [AI settings](ai-settings.md)). Pictures are shrunk in your browser first (longest side 1600 px, JPEG, at most about 1.8 MB) and the camera and location metadata is removed.
- **Limits:** texts up to 30,000 characters, one picture per import, 2 minutes for the AI to answer.
- **The picture is only read.** It is not the photo of the recipe. It is stored for the moment the AI reads it and removed right after, also if the reading fails or you leave the screen. Choose a photo for the recipe in the edit form as usual.
- **The AI only reads.** It gets no tools and no access to your Home Assistant, only the task to fill in a few fields. Its answer is treated as untrusted: it is shortened to the limits of the library, HTML in it is made harmless, and it is only ever shown as a draft. The text you import can contain instructions aimed at an AI. The AI is told to ignore them, but no AI is perfectly resistant, which is another reason why nothing is saved without your check.
- **Messages:** the card tells you if no AI is available, if the chosen entity cannot read pictures, if the AI took too long or failed, and if no recipe was found. The Home Assistant log has the details of a failure.
- **Media browser:** to hand the picture to the AI, the integration registers a media source called *Recipe Library*. It appears in the media browser as an empty folder. Pictures are not listed there, and only pictures stored by the library can be resolved through it.
