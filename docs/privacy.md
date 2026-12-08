# Access, data and privacy

[← All documentation](README.md)

- **Who can use it:** every signed-in Home Assistant user can view, add, edit and delete recipes and categories. There is one shared library and no separate permissions. Admin rights are not needed.
- **Where the data lives:** in the Home Assistant storage file `.storage/recipe_library` of your configuration folder. Photos are stored next to it in the folder `.storage/recipe_library_images/`. Both are included in normal Home Assistant backups. Do not edit these files while Home Assistant is running.
- **Authentication:** the recipe texts are only transferred over Home Assistant's authenticated WebSocket connection. Like the other frontend files, the card's JavaScript file is served without authentication; it contains no recipe data.
- **Photos are the exception.** A browser cannot send the Home Assistant login along with an image tag, so photos are served at `/api/recipe_library/image/<random id>.jpg` **without authentication**. The id is a random 128 bit value that cannot be guessed, and photos are never listed anywhere, but anyone who knows the exact URL can open that one photo, including from outside your network if your Home Assistant is reachable from the internet. Home Assistant's own image upload works the same way. Do not upload pictures you consider private. Deleting a photo, or the recipe it belongs to, deletes the file, and the old URL stops working.
- **Photo privacy:** the card re-encodes every photo in the browser (longest side 960 px, JPEG). That removes metadata such as the camera, date and GPS location. The server additionally checks that an upload really is a JPEG, PNG or WebP image of at most 2 MB and serves it with headers that stop browsers from running it as anything else.
- **Cleanup:** photos that no recipe uses (for example after an upload that was never saved) are removed at startup once they are older than 24 hours. Nothing is removed if the library file is missing, if Home Assistant could not read it, or if it holds recipes the integration could not read (a warning in the log says so), because the photos may still belong to recipes that can be restored.
- **Limits:** up to 1000 recipes and 100 categories, one photo per recipe, with length limits on all text fields.
- **Diagnostics:** the diagnostics download has counts and flags only (version, number of recipes, categories and photos, the preferred language, and whether a shopping list and AI entities are chosen). It has no recipes, no category names, no entity ids and no addresses.
- **No telemetry.**
