# Migraine diary

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/icon-dark.png">
  <img src="docs/images/icon-light.png" alt="Migraine diary icon: a calendar with a lightning bolt" width="96">
</picture>

[![Marketplace: custom repository](https://img.shields.io/badge/Marketplace-custom%20repository-41BDF5)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=the-cyberspace&repository=ha-migraine-diary&category=integration)
[![Latest release](https://img.shields.io/github/v/release/the-cyberspace/ha-migraine-diary?label=release)](https://github.com/the-cyberspace/ha-migraine-diary/releases/latest)
[![Minimum Home Assistant version (from hacs.json)](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fthe-cyberspace%2Fha-migraine-diary%2Fmain%2Fhacs.json&query=%24.homeassistant&label=Home%20Assistant&prefix=%E2%89%A5%20&color=41BDF5&logo=homeassistant&logoColor=white)](https://github.com/the-cyberspace/ha-migraine-diary/blob/main/hacs.json)
[![Validate workflow status](https://img.shields.io/github/actions/workflow/status/the-cyberspace/ha-migraine-diary/validate.yml?branch=main&label=validate)](https://github.com/the-cyberspace/ha-migraine-diary/actions/workflows/validate.yml)
[![Licence](https://img.shields.io/github/license/the-cyberspace/ha-migraine-diary?label=licence)](https://github.com/the-cyberspace/ha-migraine-diary/blob/main/LICENSE)

[![GitHub stars](https://img.shields.io/github/stars/the-cyberspace/ha-migraine-diary?style=flat&label=stars)](https://github.com/the-cyberspace/ha-migraine-diary/stargazers)
[![Downloads of all releases](https://img.shields.io/github/downloads/the-cyberspace/ha-migraine-diary/total?label=downloads)](https://github.com/the-cyberspace/ha-migraine-diary/releases)
[![Last commit](https://img.shields.io/github/last-commit/the-cyberspace/ha-migraine-diary?label=last%20commit)](https://github.com/the-cyberspace/ha-migraine-diary/commits/main)
[![Open issues](https://img.shields.io/github/issues/the-cyberspace/ha-migraine-diary?label=open%20issues)](https://github.com/the-cyberspace/ha-migraine-diary/issues)

A private migraine and headache diary inside Home Assistant. Log an episode with one tap, note the intensity,
possible triggers and the medication you took, and see your headache days, migraine days and medication days at a
glance. Two dashboard cards come with it. Everything stays on your own Home Assistant server.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/overview-dark.png">
  <img alt="Two cards with made-up demo data. Left: the diary card for 'Alex' with buttons to start a migraine or a headache episode and the counts of the last 30 days: 15 headache days, 8 migraine days and 8 medication days, close to the limit of 10. Right: the calendar card for December with headache days shaded by intensity, dots for migraine days, pill icons for medication days, and the most noted triggers of the last 90 days." src="docs/images/overview-light.png">
</picture>

*Made-up demo data in a clean Home Assistant test instance. Not a real person.*

**See it in action.** Tap **Migraine** or **Headache** when an episode starts. While it goes on, the diary card shows
a timer and chips for the intensity, aura, possible triggers and your medication. Tap **End episode** when it is over.
The calendar card shows the month at a glance; tap a day to see what happened.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logging-dark.png">
  <img alt="The diary card during a made-up migraine episode: a timer of 1 hour 25 minutes, chips for intensity (moderate selected), possible triggers (sleep and screen time selected) and medication, an End episode button and the counts of the last 30 days" src="docs/images/logging-light.png" width="460">
</picture>

> **Not medical advice.** The diary helps you keep track and prepare for a visit to your doctor. It does not diagnose
> anything. The medication limits follow the counting rules of the International Classification of Headache
> Disorders (ICHD-3) for information only. Talk to your doctor about your own situation.

## Installation

### Requirements

- Home Assistant 2026.12 or newer.

### Through the Marketplace

1. Open **Settings → Marketplace**, add this repository as a custom repository (category **Integration**), and install
   **Migraine diary**.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and choose **Migraine diary**.

[![Open your Home Assistant instance and show the add integration dialog with a specific integration pre-selected.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=migraine_diary)

### By hand

Copy `custom_components/migraine_diary` to the `custom_components` folder of your configuration and restart.

The cards come with the integration: it serves them and adds the dashboard resource itself (in YAML mode, add
`/migraine_diary/migraine-diary-card.js` as a module resource yourself).

## What you can do with it

- Start and end an episode with one tap, from the card, a button entity (also from a watch or a widget) or an action.
- Note the type (migraine or other headache), intensity, aura, possible triggers, symptoms and a note.
- Log acute medication with one tap; the integration counts medication days per ICHD-3 class.
- Add past episodes, change or delete them with actions.
- See the month in the calendar card and the history in the Home Assistant calendar.
- Build your own automations on the `migraine_diary_logged` event, for example dim the lights when an episode starts.

## What you get

One device per diary with these entities. The names follow the Home Assistant language; the entity IDs are always
English, built from the name of the diary (here **Alex**):

| Entity | Entity ID | What it shows |
|---|---|---|
| Binary sensor **Episode going on** | `binary_sensor.alex_migraine_episode_active` | On while an episode is open. |
| Buttons **Start episode** and **End episode** | `button.alex_migraine_start_episode`, `button.alex_migraine_end_episode` | One-tap logging. |
| Calendar **Episodes** | `calendar.alex_migraine_episodes` | Every episode, with a neutral title only. |
| Sensor **Headache days (30 days)** | `sensor.alex_migraine_headache_days_30d` | Days with any headache in the last 30 days; attribute for this month. |
| Sensor **Migraine days (30 days)** | `sensor.alex_migraine_days_30d` | Days with a migraine episode in the last 30 days. |
| Sensor **Acute medication days (30 days)** | `sensor.alex_migraine_medication_days_30d` | Days with counted acute medication, per class in the attributes. |
| Sensor **Medication overuse** | `sensor.alex_migraine_medication_overuse` | Below the limits, close to a limit, or at or over a limit. |
| Sensor **Days since last headache** | `sensor.alex_migraine_days_since_headache` | Whole days since the last headache; attributes `longest_free_days` (the longest stretch without headache so far) and `new_record`. |
| Sensor **Last episode** | `sensor.alex_migraine_last_episode` | When the last episode started. |
| Sensor **Average duration (30 days)** | `sensor.alex_migraine_average_duration_30d` | Disabled by default. |

Actions: `migraine_diary.start_episode`, `end_episode`, `add_episode`, `update_episode`, `delete_episode` and
`log_medication`.

Cards: `custom:migraine-diary-card` and `custom:migraine-calendar-card`, both with a visual editor.

The diary card also keeps an eye on the good days: it shows your longest stretch without headache, marks a milestone
at 7, 14, 30, 60, 100, 200 and 365 days, and says **New record** when the current stretch beats the previous one. It
only shows this in the card and never sends a notification.

## Configuration

When you add the integration you give:

- **Name of the diary**, for example the name of the person. Add one diary per person.
- **Acute medication counted from 10 days a month**: triptans, ergots, opioids and combination painkillers.
- **Simple painkillers, counted from 15 days a month**: paracetamol, aspirin and other NSAIDs.
- **Possible triggers to choose from**, shown as chips in the card.

You can change the lists later under **Configure**. Medication that is not in a list is logged but not counted.

```yaml
type: custom:migraine-diary-card
entry_id: 01J...   # optional, the first diary when empty
show_medication: true
show_triggers: true
language: en       # optional: en or nl
```

## How the data is updated

The integration has no polling: entities update when you log something, and once an hour so that the 30-day windows
move on. An episode that is left open closes by itself after 72 hours; you can still change its end.

## Privacy and data use

- The diary is health data, so it never leaves your Home Assistant server. The integration makes **no network requests**.
- The diary is stored in the private storage folder of Home Assistant and is part of your normal backups.
- Entities only carry counts, never notes, triggers or medication names. The calendar shows neutral titles.
- The cards read the diary through WebSocket commands that **only administrators** may use.
- The `migraine_diary_logged` event only says what happened (for example `started`), not the content.
- Diagnostics contain counts only.
- Removing the integration removes the diary file.

Think about where you put the cards: a dashboard on a shared wall tablet is not the right place for a health diary.

## Known limitations

- One open episode at a time per diary.
- The cards are in English and Dutch; the integration in English and Dutch.
- Weather and other possible triggers are not measured automatically. That is on purpose: notes stay your own.

## Removal

Delete the integration under **Settings → Devices & services**. This removes the diary file and the dashboard
resource. Then remove the repository in the Marketplace and restart.

## Languages

English and Dutch. Translations are welcome.

## Development

```bash
pip install -r requirements-test.txt
pytest --cov
```

All test data is made up.

## Support this project

⭐ If this project is useful to you, please give it a star on GitHub. It helps other Home Assistant users find it,
and it keeps me motivated to keep improving it. Bug reports, ideas and pull requests are just as
welcome: open an issue or a discussion.

## Contributing

Bug reports, ideas, translations and pull requests are welcome. Please read the short
[contributing guide](https://github.com/the-cyberspace/.github/blob/main/CONTRIBUTING.md) first.

New ideas and extensions are always welcome. Open a
[feature request](https://github.com/the-cyberspace/ha-migraine-diary/issues/new?template=feature_request.yml) and describe what you would like to see.

## Licence

MIT, see [LICENSE](LICENSE).
