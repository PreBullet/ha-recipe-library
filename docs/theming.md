# Theme and appearance

[← All documentation](README.md)

<p align="center"><img src="images/themes.jpg" alt="The same card in a light, a dark and a green theme" width="720"></p>

The card has no colours of its own. It only uses these Home Assistant theme variables (with neutral fallbacks if one is missing), so any theme works without extra configuration:

`--primary-color`, `--text-primary-color`, `--primary-text-color`, `--secondary-text-color`, `--ha-card-background` / `--card-background-color`, `--secondary-background-color`, `--divider-color`, `--error-color`

Tile and field backgrounds are derived from the text and card colours, the accent colour comes from `--primary-color`. The font is inherited from Home Assistant. The card loads no external fonts or scripts, and its images come only from your own Home Assistant.

**Try it:** switch the theme in your Home Assistant profile and the card follows at once, without a reload.
Custom themes work as long as they set the usual variables of Home Assistant, which every theme does.
