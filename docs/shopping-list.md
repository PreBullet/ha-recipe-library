# Shopping list

[← All documentation](README.md)

<p align="center"><img src="images/shopping-list.jpg" alt="The shopping list window of a recipe" width="320"></p>

Send the ingredients of a recipe to a to-do list of Home Assistant, for example your shopping list. The integration has no list of its own, so the items show up wherever you already use that list (dashboard, phone app, voice assistant).

- **Choose the list first:** under **Settings > Devices & services > Recipe Library > Configure** pick the **Shopping list** (any to-do list that can add items, for example *Shopping list*, *Local To-do*, *Todoist* or *Google Tasks*). The field only offers to-do lists that can take new items, other entities of Home Assistant are not listed. **Without a choice the button is not shown.** The choice is read when you send, and open cards pick it up at once, so no restart or reload is needed.
- **Use it:** open a recipe and tap **Shopping list** next to the ingredients. A window lists every ingredient with a checkbox, all ticked. Untick what you already have at home (**Select none** / **Select all** switch everything at once) and tap **Add**. A long list scrolls inside the window.
- **What is sent:** every ticked ingredient becomes **one item** of its own, in the order of the recipe, exactly as written in the recipe (for example *200 g flour*), trimmed and on one line. Nothing else is sent: not the title, not the steps. Equal lines are not merged, and the integration does not look at what is already on the list.
- **Result:** the window says how many items were added to which list. The list is named as Home Assistant shows it.
- **If the list does not take some items:** the others are added, the window says how many failed and keeps only those ticked, so one more tap tries again. If the list takes none, is not available (for example removed or offline) or no list is chosen any more, the window stays open and says so.
- **Who can use it:** like the rest of the library every signed-in user. The items always go to the list chosen in the settings, the card cannot name another list.
- **Privacy:** the ingredient texts go to the to-do integration you chose, and to its service if that is a cloud service (for example Todoist or Google Tasks). The log never contains them.
