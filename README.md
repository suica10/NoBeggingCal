# NoBeggingCal

Display calibration for people who just want to calibrate their display.

NoBeggingCal is a fork of [DisplayCAL](https://displaycal.net/) (the
[displaycal-py3](https://github.com/eoyilmaz/displaycal-py3) line), powered by
[ArgyllCMS](https://www.argyllcms.com/). It does the same job — profile and
calibrate your monitor with a colorimeter or spectrophotometer — minus the
parts that get in the way.

**Status:** 4.0 Beta 1 is out — see the Releases page.

## Why this fork exists

DisplayCAL is excellent software. It also opens a donation dialog at startup,
and free software that passes the hat around every time you launch it stops
feeling free.

So this fork keeps the calibration and drops the begging:

- **No donation dialog.** Not at startup, not ever. It is disabled in the code,
  not just hidden behind a setting that an update can quietly reset.
- **Faster profiling.** A cache in the colour-math code was silently never
  hitting, so identical conversions were recomputed throughout profile
  generation. With it fixed, the largest testchart profile — which
  DisplayCAL estimates at 51 minutes — completes in 16 minutes on the
  maintainer's machine.
- **Profile application fixes (in progress).** On some Windows setups a
  profile that DisplayCAL itself created cannot be loaded or applied from the
  GUI. We are tracing that path in the source and fixing it in the open.
- **Japanese localization (in progress).** A full `ja` message catalog, built
  against the upstream i18n framework.

The name is the spec: the only thing this software calculates is colour.
**CAL stands for calibration — not for calculating what is in your wallet.**

## What it does

Everything DisplayCAL does:

- Display calibration and profiling with ArgyllCMS
- ICC profile creation (LUT and matrix, single and multi-point white points)
- Profile verification and reporting
- 3D LUT creation for video and photo workflows
- Support for the usual instruments (Spyder, ColorMunki, i1, and the rest of
  the ArgyllCMS-supported list)

## Requirements

- Windows, macOS, or Linux
- A measurement instrument supported by ArgyllCMS
- ArgyllCMS tools (bundled with the packaged builds)

## Credits

- **DisplayCAL** — created by Florian Höch, continued by the displaycal-py3
  maintainers. This fork stands on their work and says so.
- **ArgyllCMS** — Graeme Gill's colour management engine, which does the
  actual measuring and profiling.

## License

GPL-3.0, same as DisplayCAL. See `LICENSE`.

---

日本語版: [README.ja.md](README.ja.md)
