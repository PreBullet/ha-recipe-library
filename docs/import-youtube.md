# Import from YouTube

[← All documentation](README.md)

Tap **+**, stay on **Link**, paste the link of a YouTube video and tap **Import**. Normal watch links, short links (`youtu.be`), Shorts, live and embed links work. The recipe opens in the edit form, marked as read by an AI, and **nothing is saved until you press Save**. An AI can misread amounts, units and steps, so please check the draft. The import takes about a minute, long videos take longer.

**How it works.** Home Assistant's AI Task can only hand files to an AI, not links, and Google Gemini can watch a YouTube video from its link. So for videos the integration asks Gemini directly, through the connection that the *Google Generative AI* integration of Home Assistant has set up (your API key is never read or copied). Gemini loads the video from YouTube itself and reads the recipe from what is said and shown, including text on the screen. **The video itself is not downloaded** to your Home Assistant (only its thumbnail, see below), and no extra software such as `yt-dlp` or `ffmpeg` is needed.

**The description.** Gemini only gets picture and sound of a video, not the text below it, and many cooks list the amounts only there. So Home Assistant also loads the watch page of the video, reads the description from it and hands it to Gemini as text together with the video. You only paste the link. The description is loaded within 10 seconds, with the same safeguards as other pages (only public addresses, size limit). If it cannot be loaded, the video is still read, and the draft shows a note that the description is missing, because amounts that are only listed there are then missing too. In that case copy the description and import it under **Text or photo**.

**What you need.**

- The **Google Generative AI** integration, set up in Home Assistant with an AI Task entity (Settings > Devices & services).
- In the [AI settings](ai-settings.md) choose that Google AI Task entity for **Videos**. If you leave it empty, the preferred AI Task entity of Home Assistant is used, as long as that one is a Google one. An entity of another provider cannot be used for videos, because a YouTube link can only be handed to Gemini, and the card tells you so.

**What to know.**

- **Public videos only.** Gemini cannot watch private or unlisted videos, and Google can refuse some others. The card then says that the video could not be read.
- **Google's rules apply.** Watching YouTube videos is a preview feature of the Gemini API. It uses many tokens, and Google limits how much video the free tier may watch per day (currently 8 hours). When the limit is reached the card says so. Please check Google's current documentation for limits and prices.
- **What is sent:** to Google only the plain watch address of the video (built from its 11 character video id, so playlists, times and tracking parameters of your link are dropped), the description of the video and the instructions for the AI. Your recipes and your Home Assistant data are not sent. To YouTube goes the request for the watch page of the video.
- **The consent cookie.** YouTube answers requests from some regions (for example the EU) with a page about cookies instead of the video page, unless the request carries the cookie of an accepted notice. The request for the watch page therefore carries the fixed cookie `SOCS=CAI`, which is sent to `youtube.com` only. Nothing that YouTube sets is kept. If you do not want that, you can still import such videos through **Text or photo**.
- **Best effort:** YouTube can change its pages or refuse requests without notice. This only affects the description, never the import itself.
- **The photo** is the thumbnail of the video. Home Assistant loads it from YouTube's picture server (`i.ytimg.com`) with the same safeguards as other photos, so it is only stored for the draft and removed when you cancel. If it cannot be loaded, the form tells you and you can choose a photo yourself.
- **The AI only reads.** It gets no tools and no access to your Home Assistant. Its answer is treated as untrusted and shown only as a draft, exactly like in [Import from text or a photo](import-text-photo.md). A video can contain spoken or written instructions aimed at an AI, which is one more reason why nothing is saved without your check.
- **Language:** the recipe stays in the language of the video and is not translated.
- **Limits:** 3 minutes for the AI to answer.

**Fallback.** If a video cannot be read (or your Gemini limit is reached), copy the description of the video, where many creators write the recipe, and paste it under **Text or photo**.

**A note on stability.** To hand a link to Gemini, the integration uses the client object that the Google Generative AI integration keeps internally. That is not a public interface of Home Assistant, so a Home Assistant or Google integration update could stop it from working. The integration checks everything it relies on and then answers with the message that Gemini is not available for videos, it never breaks the rest of the library. If this happens please open an issue with your Home Assistant version.
