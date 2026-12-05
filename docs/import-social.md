# Import from social media

[← All documentation](README.md)

Tap **+**, stay on **Link**, paste the link of a post and tap **Import**. This works for posts on **Instagram** (posts and Reels), **Facebook** (posts, videos, Reels) and **X** (formerly Twitter), also with the short and share links that the apps hand out (for example `fb.watch` or `facebook.com/share/…`: only their redirect is followed to find the post, the page behind it is not loaded, because the embedding interfaces do not take short links). Links of Threads, Pinterest, Reddit and Bluesky are tried through their page as well, as far as they show their text without a login. The recipe opens in the edit form, marked as read from the text of the post, and **nothing is saved until you press Save**. An AI can misread amounts, units and steps, so please check the draft.

**The text, not the video.** Cooks on social media mostly write the recipe into the caption of a post, or into the text of a tweet. The platforms do not let anyone without an account watch or download their videos, and apart from YouTube no AI can watch a video from its link. So the integration reads the **text of the post**:

1. The official embedding interface (oEmbed) of the platform, which works without an account and names the caption and a thumbnail: X (`publish.x.com/oembed`), and Instagram and Facebook (the oEmbed of Meta at `graph.facebook.com`, which needs no access token and only returns public content).
2. If that gives nothing, the preview data that every page names for sharing (`og:title`, `og:description`, `og:image`).
3. An AI turns that text into a recipe. The video is **not downloaded or watched**, nothing logs in to any account, no cookies are used and no extra software is needed.

**If the recipe is only in the video** (spoken or shown, not written), there is no text to read, and the card says so. Then copy the caption or take a screenshot of the recipe and use **Text or photo**.

**What you need.** An AI Task entity of any provider, chosen for **Websites and text** in the [AI settings](ai-settings.md) (or the preferred one of Home Assistant). It does not have to be Gemini. Without an AI the card tells you that none is available.

**What to know.**

- **Public posts only.** Private, deleted and restricted posts cannot be read. The platforms often show a login page instead, which counts as "no text", and the card says that the text could not be read.
- **Best effort.** Platforms change or close their interfaces without notice (Meta and X have done so before), and may refuse requests from servers. The import has been tried with real Instagram and Facebook posts and works there. X has only been tested with simulated answers in the documented format, not against the live service. If a platform stops working, the rest of the library is not affected, and **Text or photo** still works for every source. Home Assistant writes what went wrong to its log (at info level), for example what a platform answered and where a short link led.
- **What is sent:** to the platform only the address of the post, cleaned of tracking (only scheme, host and path stay, plus for Facebook the few parameters that name the post, because share links carry identifiers of the person who shared them). Home Assistant contacts the platform from your server, so it sees the address of your server, not your device. To the AI provider go the text of the post (at most 30,000 characters) and the instructions. Your recipes and your Home Assistant data are not sent.
- **The same safeguards as for other pages:** only public addresses are loaded, redirects are checked again at every step, and answers are limited in size and time.
- **The source** of the recipe is the cleaned address of the post (for a share link the address it leads to), so you can find the original again.
- **The photo** is the thumbnail named by the platform, or the preview picture of the page. It is only stored for the draft and removed when you cancel. If there is none, the form tells you and you can choose a photo yourself.
- **The AI only reads.** It gets no tools and no access to your Home Assistant. The text of a post is treated as untrusted, it is wrapped so that it cannot end the frame it is placed in, and the answer is shown only as a draft, exactly like in [Import from text or a photo](import-text-photo.md).
- **Respect the platforms and the creators.** The integration only loads the one post you enter, when you enter it, and uses the interfaces that the platforms publish for embedding posts and for link previews. Please respect their terms and the rights of the creators; a saved recipe is meant for your own use.
- **Language:** the recipe stays in the language of the post and is not translated.
