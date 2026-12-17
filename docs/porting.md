# Bring Polyink to another tablet

Start with a single writable page. Open a [device proposal](https://github.com/PragalvaXFREZ/polyink/issues/new?template=device-support.yml) with the model, firmware, SDK and a physical tester.

1. Load the same offline lesson data as the demo. Keep device paths and native calls under `devices/<platform>/`.
2. Draw a mark near each corner. Verify pen alignment, pressure, erasing and palm rejection on the panel.
3. Switch from a dense worksheet to a blank page. Check ghosting, flashes and missing strokes. Time input and visible refresh separately.
4. Save synthetic ink, close the app and reopen the page. Check that a different page layout never displays the old marks.
5. Exit normally and through a simulated failure. Verify that the stock interface returns and the user's documents remain untouched.

Record model, firmware, build revision and known failures. Share synthetic exercises only. A successful cross-build proves compilation. Device support requires results from the physical panel.
