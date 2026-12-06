# Installation and setup

[← All documentation](README.md)

Recipe Library is a custom integration that brings its own dashboard card. You install the integration,
set it up once and add the card to a dashboard. It takes about two minutes.

## 1. Install the integration

### HACS (recommended)

The quickest way, if you use [HACS](https://hacs.xyz): [![Open your Home Assistant instance and open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=PreBullet&repository=ha-recipe-library&category=integration)

Or by hand (in recent Home Assistant versions the HACS entry may be called **Marketplace**):

1. In HACS open the menu (three dots) and choose **Custom repositories**.
2. Add `https://github.com/PreBullet/ha-recipe-library` with the category **Integration**.
3. Download **Recipe Library** and restart Home Assistant.

Then continue with *Set up the integration* below.

### Manual

Copy the folder `custom_components/recipe_library` into the `custom_components` folder of your Home Assistant configuration, restart, then continue with *Set up the integration* below.

## 2. Set up the integration

Go to **Settings > Devices & services > Add integration** and add **Recipe Library**, or use this button:
[![Open your Home Assistant instance and start setting up this integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=recipe_library)

Confirm the dialog. There is only one library per Home Assistant, and nothing else has to be filled in.

## 3. Add the card to a dashboard

The integration serves and registers the card itself. You do **not** need to add a dashboard resource and you do not need to install a separate card.

1. Edit a dashboard, choose **Add card** and pick **Recipe Library** (or use the YAML below).
2. If the card is not listed right after installing, reload the browser page (hard refresh).

```yaml
type: custom:recipe-library-card
```

## Card options

| Option    | Default              | Description                                                              |
| --------- | -------------------- | ------------------------------------------------------------------------ |
| `title`   | `Recipes` / `Rezepte` | Heading of the card. Use your own text, or an empty string to hide it, then the top of the card holds only the search field. |
| `columns` | `2`                  | Recipe tiles per row, 1 to 6.                                            |
| `height`  | `min(78vh, 720px)`   | Card height: a number (pixels) or any CSS length such as `600px` or `70vh`. |

```yaml
type: custom:recipe-library-card
title: Cookbook
columns: 3
height: 640
```

The card is available in English and German and uses your Home Assistant language. Other languages show English.

## Settings of the integration

Open **Settings > Devices & services > Recipe Library > Configure** to choose:

- the [preferred language](language-and-translation.md) of your recipes,
- the [shopping list](shopping-list.md) the ingredients are sent to,
- the [AI Task entities](ai-settings.md) for the imports that need an AI.

All of it is optional, and a change applies at once without a restart.

Something does not work? See [Troubleshooting](troubleshooting.md).

## Updating

HACS tells you about new versions. After an update restart Home Assistant and reload the browser page
(a hard refresh if the old card still shows).

## Removing

Delete the integration under **Settings > Devices & services**, then remove it in HACS (or delete the folder
`custom_components/recipe_library`). Your recipes stay in the storage files described in
[Access, data and privacy](privacy.md) until you delete them by hand.
