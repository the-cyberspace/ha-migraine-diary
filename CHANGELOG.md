# Changelog

All notable changes to this project are documented in this file. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [semantic versioning](https://semver.org/).

## Unreleased

## 0.3.0 (2026-12-27)

### Added

- Headache-free stretches: the sensor **Days since last headache** has the attributes `longest_free_days` (the longest
  stretch without headache in the diary, the current one included) and `new_record`.
- The diary card shows the longest stretch so far, a milestone at 7, 14, 30, 60, 100, 200 and 365 days, and
  "New record" when the current stretch beats the previous record. Quietly, in the card only; it never notifies.

## 0.2.0 (2026-12-22)

### Changed

- Entity IDs are English whatever the language of Home Assistant: `<diary name>_migraine_<what>`, for example
  `sensor.alex_migraine_days_30d` and `binary_sensor.alex_migraine_episode_active`. The names shown in the UI still
  follow the language. Existing entities keep their ID.
- Cards: count tiles with an icon and a bigger number, and a calm pulsing dot while an episode goes on.

## 0.1.0 (2026-12-22)

### Added

- First version: a private diary per person with episodes (type, intensity, aura, triggers, symptoms, note) and
  acute medication; counts of headache, migraine and medication days over 30 days; medication overuse level after the
  ICHD-3 counting rules; calendar, buttons and actions; a diary card and a calendar card in English and Dutch.
