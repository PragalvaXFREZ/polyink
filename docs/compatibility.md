# Device compatibility

| Target | Evidence | Limit |
| --- | --- | --- |
| reMarkable Paper Pro | The original prototype ran on firmware 3.29.1.0, OS 6.0.112, Qt 6.10.3. The photos show that build. | Experimental. The reorganized source needs a fresh physical trial. |
| Desktop demo | Qt Quick can exercise lessons, navigation and saved state offscreen. | A mouse cannot verify Marker latency, palm rejection or e-paper refresh. |
| Other e-ink tablets | No verified port yet. | Each model needs its own input, display and recovery checks. |

## Before a tablet trial

Read the manufacturer's [Developer Mode](https://developer.remarkable.com/documentation/developer-mode) and [recovery instructions](https://developer.remarkable.com/documentation/recovery-mode). Enabling Developer Mode erases the tablet and weakens its security. Keep a backup outside this project. Use a spare, prepared device.

The prototype returned to notebooks after a timed session. Cover, sleep, reboot, unlock and recovery still need physical checks. Keep the tablet attended until the notebook interface returns. Never bypass a firmware mismatch.

Follow the [Paper Pro instructions](../devices/remarkable/) for the exact build and launch requirements.
