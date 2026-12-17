# Import from a web page

[← All documentation](README.md)

Tap **+**, stay on **Link**, paste the link of a recipe page (the button in the field pastes from the clipboard where the browser allows it) and tap **Import**. The recipe opens in the edit form so you can check and change it. **Nothing is saved until you press Save**, and cancelling throws the draft away, including its photo.

What is taken over: the title, the time (total time, or preparation plus cooking time), the servings, the ingredients, the instructions, the description (as notes), the address as source and the main photo. Categories are not set, choose them while you check the recipe.

**The photo.** It is taken from the recipe data of the page, and if that does not work out, from the preview picture of the page (the `og:image` that sites name for sharing). Up to four addresses are tried one after the other, within 20 seconds in total, and the picture is requested like a browser would do it, with the site of the page as origin (only its host name, never the path), because some picture servers only answer then. If there is still no photo, the edit form says why (no photo on the page, too large, could not be loaded) and you can choose a photo yourself.

**How it works.** Most recipe sites describe their recipes in a structured way for search engines (schema.org `Recipe` data in a `<script type="application/ld+json">` block). The import reads exactly that. For such pages **no AI is used**, so no provider is needed and nothing leaves your Home Assistant except the request for the page.

**Pages without structured data.** If a page has no such data, the import falls back to an AI, **if one is available** (an AI Task entity chosen in the [AI settings](ai-settings.md), or the preferred one of Home Assistant). Then the visible text of the page (without scripts, menus and footer, at most 30,000 characters) is sent to the provider behind that entity, and the result opens in the edit form with a note that an AI read it. The photo is looked for on the page like for any other import. If no AI is available you get the message that no recipe was found, and nothing is sent anywhere. Pages with hardly any text of their own (for example because they only show the recipe after JavaScript has run) are not sent either.

**What does not work (yet):**

- Pages that only show the recipe after JavaScript has run, and pages that block automated access. You get a message. Copying the text of the page, or a screenshot of it, into **Text or photo** works for those.
- Pages that only use the older microdata format.
- Photos that are not JPEG, PNG or WebP (for example AVIF), or larger than 2 MB. The recipe is imported without a photo then and the form tells you.
- Pages in your own network (see below).

**Safety.** The Home Assistant server loads the address, and every signed-in user can trigger that. To keep it from being misused to reach other devices in your network, only public web pages are loaded:

- only `http` and `https` on the standard ports (80 and 443), and no addresses with a login in them,
- no addresses that lead to your own network or to Home Assistant itself (private, loopback, link-local, carrier-grade NAT and similar ranges, IPv4 and IPv6). This is checked for addresses written as numbers, for host names at the moment they are resolved (the address that is checked is the one that is connected to) and for every redirect, at most 5. An address written as a number is only accepted in the usual form of four decimal numbers: shorthand and alternative spellings such as `127.1`, `2130706433`, `0177.0.0.1` or `0x7f.1`, which the network stack would read as an IP address, are refused,
- pages up to 4 MB and photos up to 2 MB, 15 seconds per download, at most two imports at the same time,
- only the recipe data that was read is passed on, never the page itself. No cookies are kept.

A recipe site that runs on a device in your own network can therefore not be imported, enter such recipes by hand.

**Photos from the web** are stored as they were downloaded. Like all photos they are served at a random, unguessable address (see [Access, data and privacy](privacy.md)) and they are removed when the draft is cancelled or the recipe is deleted. The shrinking and metadata removal of the browser only applies to photos you choose yourself.
