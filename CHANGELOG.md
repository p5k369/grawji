# Changelog

## [0.9.2](https://github.com/p5k369/grawji/compare/v0.9.1...v0.9.2) (2026-12-21)


### Bug Fixes

* **camera:** eject a camera the desktop has mounted ([#238](https://github.com/p5k369/grawji/issues/238)) ([0b33fb2](https://github.com/p5k369/grawji/commit/0b33fb2445c2973afc08f8a39ebbbc1d75179b3c)), refs [#237](https://github.com/p5k369/grawji/issues/237)
* **flatpak:** find the camera on Flatpak older than 1.16 ([#240](https://github.com/p5k369/grawji/issues/240)) ([300c47b](https://github.com/p5k369/grawji/commit/300c47b0a568e0fd507b4ba68c5c3a1f4a51e48e))

## [0.9.1](https://github.com/p5k369/grawji/compare/v0.9.0...v0.9.1) (2026-12-11)


### Bug Fixes

* **browse:** keep the filter when the folder changes ([#235](https://github.com/p5k369/grawji/issues/235)) ([42335c0](https://github.com/p5k369/grawji/commit/42335c09763aa62a8be86a9ae3317d44222db651))
* **browse:** leave the grid on a double click in the filmstrip ([#233](https://github.com/p5k369/grawji/issues/233)) ([bf3a1fd](https://github.com/p5k369/grawji/commit/bf3a1fd67b50214e3df34df6b66b4b0f70b1329d))
* **export:** put the open image back on the camera after a batch ([5bb170c](https://github.com/p5k369/grawji/commit/5bb170c1e44a5fde43a440dbac728f4e6b4276c6))
* **export:** report a finished batch when the open image does not come back ([9755252](https://github.com/p5k369/grawji/commit/9755252166c5c489d2a68c4aafe3bb9f22508690))
* **exposure:** store the exposure an edit match found ([#234](https://github.com/p5k369/grawji/issues/234)) ([8cf2647](https://github.com/p5k369/grawji/commit/8cf2647dfcbc4159a1310647d23af1783605ec90))
* **files:** keep the view and the sidecar right when a move goes wrong ([#222](https://github.com/p5k369/grawji/issues/222)) ([1a11b76](https://github.com/p5k369/grawji/commit/1a11b76033753b241e95ba5c6d06ee166c144d63))
* **filmstrip:** glide as fast to the right as to the left ([#219](https://github.com/p5k369/grawji/issues/219)) ([0e20f77](https://github.com/p5k369/grawji/commit/0e20f7769c33eed7a504ad37d020174b6f348471))
* **filmstrip:** leave the arrow keys to sliders in dialogs and popovers ([1a11b76](https://github.com/p5k369/grawji/commit/1a11b76033753b241e95ba5c6d06ee166c144d63))
* **filmstrip:** stop a glide when the other arrow key takes over ([5bb170c](https://github.com/p5k369/grawji/commit/5bb170c1e44a5fde43a440dbac728f4e6b4276c6))
* **recipes:** export FP profiles with the lens optimizer on ([#223](https://github.com/p5k369/grawji/issues/223)) ([b2fcd75](https://github.com/p5k369/grawji/commit/b2fcd756abe95a4a3e11a8ceb3611531f51bcd89))
* **recipes:** keep a recipe picture when the image changes meanwhile ([9755252](https://github.com/p5k369/grawji/commit/9755252166c5c489d2a68c4aafe3bb9f22508690))
* **recipes:** keep the library when a save fails or the file is damaged ([#221](https://github.com/p5k369/grawji/issues/221)) ([5bb170c](https://github.com/p5k369/grawji/commit/5bb170c1e44a5fde43a440dbac728f4e6b4276c6))
* **recipes:** start with a damaged library and keep every copy of it ([#225](https://github.com/p5k369/grawji/issues/225)) ([9755252](https://github.com/p5k369/grawji/commit/9755252166c5c489d2a68c4aafe3bb9f22508690))


### Performance

* **recipes:** write the library once after a run of pictures ([1a11b76](https://github.com/p5k369/grawji/commit/1a11b76033753b241e95ba5c6d06ee166c144d63))

## [0.9.0](https://github.com/p5k369/grawji/compare/v0.8.2...v0.9.0) (2026-11-22)


### Features

* **recipes:** rework the recipe manager around a selection ([#210](https://github.com/p5k369/grawji/issues/210)) ([aab087e](https://github.com/p5k369/grawji/commit/aab087e5972c48c2f293d75d80304d1c29bf7f8a))
* **recipes:** try the selected recipes on the open image ([#216](https://github.com/p5k369/grawji/issues/216)) ([aa5e5a6](https://github.com/p5k369/grawji/commit/aa5e5a6d912742301bfda393109b51d7ab234c13))


### Bug Fixes

* **camera:** transfer into banks with D-Range Priority on ([#214](https://github.com/p5k369/grawji/issues/214)) ([4ea402e](https://github.com/p5k369/grawji/commit/4ea402ecd38683314eea999043a0393fc6956b7c))

## [0.8.2](https://github.com/p5k369/grawji/compare/v0.8.1...v0.8.2) (2026-11-04)


### Bug Fixes

* **deb:** vendor rawpy for every supported Python ([#202](https://github.com/p5k369/grawji/issues/202)) ([b2df157](https://github.com/p5k369/grawji/commit/b2df1572775255d6a5b244628f7f8d7ba9ac282d))

## [0.8.1](https://github.com/p5k369/grawji/compare/v0.8.0...v0.8.1) (2026-11-04)


### Bug Fixes

* **imaging:** keep the RAF orientation on glycin-backed pixbuf loaders ([#199](https://github.com/p5k369/grawji/issues/199)) ([e222398](https://github.com/p5k369/grawji/commit/e222398c2b99854d3ebc6609108a8200cbedac51))

## [0.8.0](https://github.com/p5k369/grawji/compare/v0.7.1...v0.8.0) (2026-11-03)


### Features

* **transplant:** develop foreign RAFs through the connected body ([#184](https://github.com/p5k369/grawji/issues/184)) ([7cd98fe](https://github.com/p5k369/grawji/commit/7cd98fe46b48ee0112b784b12019fbfd78a77838))
* **transplant:** keep one carrier per dynamic range ([#197](https://github.com/p5k369/grawji/issues/197)) ([9275785](https://github.com/p5k369/grawji/commit/927578536bf51d8c3bf42b1667713274722274d3))
* **transplant:** open foreign RAFs in the app through a registered carrier ([#190](https://github.com/p5k369/grawji/issues/190)) ([b3d5b09](https://github.com/p5k369/grawji/commit/b3d5b09fa81f720218e37f9be916e136a38828c8))
* **ui:** ship the new application icon ([#193](https://github.com/p5k369/grawji/issues/193)) ([5c59f3a](https://github.com/p5k369/grawji/commit/5c59f3a177d9c4ab5f8d901f1aefd61eebd5e05e))


### Bug Fixes

* **imaging:** load GExiv2 0.16 as well as 0.10 ([#191](https://github.com/p5k369/grawji/issues/191)) ([57f9338](https://github.com/p5k369/grawji/commit/57f9338823f4450d108a6dd6011ad10b6c607b59))
* **ui:** keep typed letters out of the main window's hotkeys ([#192](https://github.com/p5k369/grawji/issues/192)) ([a4c2f64](https://github.com/p5k369/grawji/commit/a4c2f64e5523a366fbe01e88a5d033058700f029)), closes [#186](https://github.com/p5k369/grawji/issues/186)
* **ui:** warn once about another body's RAFs, not per image ([#195](https://github.com/p5k369/grawji/issues/195)) ([a712ae0](https://github.com/p5k369/grawji/commit/a712ae0253380a5ce9f5cda71edafa934f1881b8))

## [0.7.1](https://github.com/p5k369/grawji/compare/v0.7.0...v0.7.1) (2026-10-11)


### Bug Fixes

* **recipes:** tell up front how long a recipe search takes ([#179](https://github.com/p5k369/grawji/issues/179)) ([77404fa](https://github.com/p5k369/grawji/commit/77404fa404b1a7d255749672ad0023e59a77e742))

## [0.7.0](https://github.com/p5k369/grawji/compare/v0.6.0...v0.7.0) (2026-10-11)


### Features

* **browse:** introducing marks for images ([#161](https://github.com/p5k369/grawji/issues/161)) ([04b941f](https://github.com/p5k369/grawji/commit/04b941f33b18f563c157e9a81cbba2067a1606f1))
* **develop:** develop a RAW+JPEG shot from its camera JPEG ([#164](https://github.com/p5k369/grawji/issues/164)) ([4f2b5ae](https://github.com/p5k369/grawji/commit/4f2b5ae5005e67c14018e307add133990119f8b1))
* **export:** resample every export at maximum quality ([#159](https://github.com/p5k369/grawji/issues/159)) ([e6bc4c4](https://github.com/p5k369/grawji/commit/e6bc4c48aef46654dcacf30eef6fd7707315c996))
* **recipes:** align edits by perspective, judge the match by its look ([#175](https://github.com/p5k369/grawji/issues/175)) ([e3ea08a](https://github.com/p5k369/grawji/commit/e3ea08a82a439f251ac0701ec52984804652b65c))
* **recipes:** find the recipe closest to an edited export ([#171](https://github.com/p5k369/grawji/issues/171)) ([e85f98f](https://github.com/p5k369/grawji/commit/e85f98f9dd3b21f5b5094cb7f5521e2662ed5a73))
* **recipes:** import the recipe a photo was shot with ([#166](https://github.com/p5k369/grawji/issues/166)) ([9a921e8](https://github.com/p5k369/grawji/commit/9a921e86a3fcc9efaa57a439d680f6dfc634b36f))
* **recipes:** match an edit's texture on request ([e51517a](https://github.com/p5k369/grawji/commit/e51517a4d90aa6260e508eeae881231f3aa02e32))
* **recipes:** undo and redo recipe edits ([e51517a](https://github.com/p5k369/grawji/commit/e51517a4d90aa6260e508eeae881231f3aa02e32))
* **recipes:** undo and redo recipe edits ([#178](https://github.com/p5k369/grawji/issues/178)) ([e51517a](https://github.com/p5k369/grawji/commit/e51517a4d90aa6260e508eeae881231f3aa02e32))


### Bug Fixes

* **camera:** name a bank after the recipe dropped on it ([#165](https://github.com/p5k369/grawji/issues/165)) ([0ea9e15](https://github.com/p5k369/grawji/commit/0ea9e15c576644daca3fa5b0f7b9c7c1f2a5c78e))
* **develop:** browse images without a camera ([#173](https://github.com/p5k369/grawji/issues/173)) ([bcc8a4f](https://github.com/p5k369/grawji/commit/bcc8a4fe9799b10f32e930dbed401eeb8598e976))
* **info:** hide the aperture a manual lens leaves unknown ([#174](https://github.com/p5k369/grawji/issues/174)) ([987b63a](https://github.com/p5k369/grawji/commit/987b63aeec6918c4c04139ff68ac89191fd42989))
* **recipes:** find the edit's look past misleading first steps ([e51517a](https://github.com/p5k369/grawji/commit/e51517a4d90aa6260e508eeae881231f3aa02e32))
* **recipes:** tune every film simulation close behind the leader ([e51517a](https://github.com/p5k369/grawji/commit/e51517a4d90aa6260e508eeae881231f3aa02e32))
* **recipes:** tune the film simulation white balancing hides ([#176](https://github.com/p5k369/grawji/issues/176)) ([70fb0db](https://github.com/p5k369/grawji/commit/70fb0db606b0bb6d0d832670493724f187b240f1))
* **ui:** show action icons in dark mode on GTK 4.14 ([#172](https://github.com/p5k369/grawji/issues/172)) ([f628d65](https://github.com/p5k369/grawji/commit/f628d650f24d19c5ff3cd6ddf74e8d9ad814ddf3))


### Performance

* **export:** warp 16-bit keystone exports through lsdetect ([#156](https://github.com/p5k369/grawji/issues/156)) ([d441239](https://github.com/p5k369/grawji/commit/d4412398f505a718f0ba30a8992703b60c349c7d))

## [0.6.0](https://github.com/p5k369/grawji/compare/v0.5.1...v0.6.0) (2026-09-27)


### Features

* **browse:** add a grid view of the folder ([#145](https://github.com/p5k369/grawji/issues/145)) ([7d51653](https://github.com/p5k369/grawji/commit/7d51653477402de2c66f374f89764b11885d38ea))
* **crop:** automatic perspective correction ([#149](https://github.com/p5k369/grawji/issues/149)) ([237d65e](https://github.com/p5k369/grawji/commit/237d65e9c103c5649532a84a9c80321ed79f7c9c))
* **export:** add 16-bit JPEG XL output ([#136](https://github.com/p5k369/grawji/issues/136)) ([f4fe4a3](https://github.com/p5k369/grawji/commit/f4fe4a39586d97a9d8ed10224abe3de39d4aa37b))
* **export:** add 8-bit JPEG XL output ([#142](https://github.com/p5k369/grawji/issues/142)) ([4a725e0](https://github.com/p5k369/grawji/commit/4a725e0cff711abf7d7e3ff251a8f3f73a130718))
* **export:** add HEIF output rendered by the camera ([#132](https://github.com/p5k369/grawji/issues/132)) ([9dd7a47](https://github.com/p5k369/grawji/commit/9dd7a47f8c30ff03ebe221a51fde839c61714d3b))
* **export:** add TIFF 8-bit and 16-bit export support ([#135](https://github.com/p5k369/grawji/issues/135)) ([7ae7b9a](https://github.com/p5k369/grawji/commit/7ae7b9a206c41fb3deac69136fe314091f6fba97))
* **export:** optional JPEG XL output and passthrough for untouched single exports added ([#128](https://github.com/p5k369/grawji/issues/128)) ([18c8ec8](https://github.com/p5k369/grawji/commit/18c8ec8cf230e9b0cca14890723071d3b98f138f))


### Bug Fixes

* **export:** turn a rotated TIFF upright before editing it ([#139](https://github.com/p5k369/grawji/issues/139)) ([ca4bd4a](https://github.com/p5k369/grawji/commit/ca4bd4a02d1e82f1a225d37e073276df52b6b69c))
* **files:** advance off a trashed image and keep the strip position ([#147](https://github.com/p5k369/grawji/issues/147)) ([5e68089](https://github.com/p5k369/grawji/commit/5e68089b76a3286ef45f7271d9a678622f1386e2))
* **flatpak:** ship cjxl so JPEG XL exports work in the sandbox ([#130](https://github.com/p5k369/grawji/issues/130)) ([205925a](https://github.com/p5k369/grawji/commit/205925ad6b3247322c6d354e0d792909a49c8734))
* **level:** prefer the smaller correction when ranking suggestions ([#140](https://github.com/p5k369/grawji/issues/140)) ([91293c1](https://github.com/p5k369/grawji/commit/91293c1c2b6a97fa0ef18359ef4aec9559987158))


### Performance

* **grid:** paint the EXIF thumb first, then sharpen ([#151](https://github.com/p5k369/grawji/issues/151)) ([900eb16](https://github.com/p5k369/grawji/commit/900eb168581344e98e4220ab11e1fd51a6e0b26e))
* **preview:** vectorise the clipping overlay and the gray rows ([#133](https://github.com/p5k369/grawji/issues/133)) ([a53d493](https://github.com/p5k369/grawji/commit/a53d493f878fe4600cf813a5dcb6ae10ff17117e))
* skip the histogram when hidden, downscale it off-thread ([#150](https://github.com/p5k369/grawji/issues/150)) ([b0483d6](https://github.com/p5k369/grawji/commit/b0483d6593ad849263318e3daacb1efaeb390c0b))

## [0.5.1](https://github.com/p5k369/grawji/compare/v0.5.0...v0.5.1) (2026-09-14)


### Bug Fixes

* **camera, ui:** correct the pane model source and tame the reconnect ([#120](https://github.com/p5k369/grawji/issues/120)) ([076fd85](https://github.com/p5k369/grawji/commit/076fd8572634713fbad389c08cdd61b16d17a973))

## [0.5.0](https://github.com/p5k369/grawji/compare/v0.4.1...v0.5.0) (2026-09-14)


### Features

* **recipe, ui:** apply recipes with assignable number keys ([#107](https://github.com/p5k369/grawji/issues/107)) ([27e7762](https://github.com/p5k369/grawji/commit/27e7762c3f308e8dc2b4e209fa477e51dd71eed5))


### Bug Fixes

* **camera:** make X-T3 bank transfers survive checksum drift ([#112](https://github.com/p5k369/grawji/issues/112)) ([a09ac56](https://github.com/p5k369/grawji/commit/a09ac568052713941c188fb850d996fe1d974365))
* **camera:** survive missing preset properties and 4-bank bodies ([#115](https://github.com/p5k369/grawji/issues/115)) ([43a88bc](https://github.com/p5k369/grawji/commit/43a88bc370550b0f8226dade280f919ce54e702e))
* **capabilities:** assume the latest firmware per body ([#109](https://github.com/p5k369/grawji/issues/109)) ([0724832](https://github.com/p5k369/grawji/commit/0724832525b4787b39e03eacca3bdfba9768ee7b))
* **capabilities:** correct per-body feature availability ([#116](https://github.com/p5k369/grawji/issues/116)) ([e05fa65](https://github.com/p5k369/grawji/commit/e05fa659d5575948cf7e0c407c6969fbdc59c56a))
* **release:** call the release build directly ([#105](https://github.com/p5k369/grawji/issues/105)) ([fd1dc41](https://github.com/p5k369/grawji/commit/fd1dc41c9df8f81309d4857c52e0cba66d1a8bab))
* **ui:** list the missing shortcuts in the shortcuts dialog ([#110](https://github.com/p5k369/grawji/issues/110)) ([b82789f](https://github.com/p5k369/grawji/commit/b82789fec1c3bc70a3d165489c76d3e4489026e9))

## [0.4.1](https://github.com/p5k369/grawji/compare/v0.4.0...v0.4.1) (2026-09-11)


### Bug Fixes

* **release:** attach the flatpak bundle to a draft release before publishing ([#102](https://github.com/p5k369/grawji/issues/102)) ([9e155eb](https://github.com/p5k369/grawji/commit/9e155eb22ba2478b1a1319dac1aac3995ca30cdf))

## [0.4.0](https://github.com/p5k369/grawji/compare/v0.3.1...v0.4.0) (2026-09-11)


### Features

* **cli:** add version flag for displaying application version ([#90](https://github.com/p5k369/grawji/issues/90)) ([8451682](https://github.com/p5k369/grawji/commit/845168241bcb06a059f939a8d890a53f55463f57))
* **recipe, ui:** copy the current recipe to the clipboard as text ([#96](https://github.com/p5k369/grawji/issues/96)) ([52b5a77](https://github.com/p5k369/grawji/commit/52b5a77157e224d2bb41368d53e3972895fcbf3f))
* **ui, recipe:** add search functionality to recipe manager ([#93](https://github.com/p5k369/grawji/issues/93)) ([6163c5e](https://github.com/p5k369/grawji/commit/6163c5e8e05d8d335a4f1bf2f234560a02140af6))


### Bug Fixes

* **export:** flatten alpha after rotation bake so JPEG export works on glycin runtimes ([#101](https://github.com/p5k369/grawji/issues/101)) ([ec4d4e6](https://github.com/p5k369/grawji/commit/ec4d4e68669c8ab0346e34702cb0004df31287f7))
* **ui:** debounce the per-image EV sidecar write ([#98](https://github.com/p5k369/grawji/issues/98)) ([d317512](https://github.com/p5k369/grawji/commit/d317512df9e8b97a78b1434f831fe16f35f6fccd))


### Performance

* **ui, preview:** add threaded JPEG decoding for smoother preview rendering ([#94](https://github.com/p5k369/grawji/issues/94)) ([1aba576](https://github.com/p5k369/grawji/commit/1aba57654509648ed8068baa7da129f07656551e))

## [0.3.1](https://github.com/p5k369/grawji/compare/v0.3.0...v0.3.1) (2026-09-07)

### Bug Fixes

* **core, desktop:** improve desktop integration for better app identification ([#86](https://github.com/p5k369/grawji/issues/86)) ([abfe895](https://github.com/p5k369/grawji/commit/abfe895e55cb3efea920b08a7bfc3bd8c06c1083))


## [0.3.0](https://github.com/p5k369/grawji/compare/v0.2.0...v0.3.0) (2026-09-04)

### Features

* **ui, recipe:** add duplicate recipe detection and clipping visualization ([#82](https://github.com/p5k369/grawji/issues/82)) ([8359de6](https://github.com/p5k369/grawji/commit/8359de602ee90b5c2f9e577c28403aa070cb8ce4))
* **recipe, ui:** introduce thumbnail generation and comment support ([#81](https://github.com/p5k369/grawji/issues/81)) ([09b505c](https://github.com/p5k369/grawji/commit/09b505c683647a60339b6cec3526760c6a8b4d8c))
* **camera, recipe:** improve dynamic range handling and normalization ([#80](https://github.com/p5k369/grawji/issues/80)) ([5df062b](https://github.com/p5k369/grawji/commit/5df062bb94a8841ea47cbefc794e59a2beaacc02))
* **recipe, camera:** add "Auto" dynamic range support across modules ([#79](https://github.com/p5k369/grawji/issues/79)) ([345f901](https://github.com/p5k369/grawji/commit/345f9012eb64ab16076f95ea92a80ff19e0427af))
* **recipe, ui:** add the ability to paste and apply recipes from clipboard text ([#78](https://github.com/p5k369/grawji/issues/78)) ([04b3954](https://github.com/p5k369/grawji/commit/04b3954f111a984dcf33cbb2b3f9580fb8cbb11f))
* **core, ui:** enhance file and folder handling capabilities ([#77](https://github.com/p5k369/grawji/issues/77)) ([fe1f70f](https://github.com/p5k369/grawji/commit/fe1f70f400f5906ad34876ef778fb60bb9c2f153))
* **recipe, ui:** keep modified recipes across images, split EV out ([#76](https://github.com/p5k369/grawji/issues/76)) ([d08c5ae](https://github.com/p5k369/grawji/commit/d08c5aec5f00e6d41d797072ea297af8c30ff4e5))
* **filmstrip, ui:** introduce filtering by camera metadata ([#72](https://github.com/p5k369/grawji/issues/72)) ([931597a](https://github.com/p5k369/grawji/commit/931597af35e73666aa569a2a118d5ecda803f4a5))
* **camera, ui:** add camera backup and restore functionality ([#71](https://github.com/p5k369/grawji/issues/71)) ([41d04eb](https://github.com/p5k369/grawji/commit/41d04ebdf59704a98de08c54867efdb31175e6a8))
* **recipe, ui:** add recipe tryout grid with render previews ([#69](https://github.com/p5k369/grawji/issues/69)) ([d295cfb](https://github.com/p5k369/grawji/commit/d295cfb1836a7a15b03fe5b132ea123a5798775f))
* **crop, ui:** add auto level for horizon detection ([#66](https://github.com/p5k369/grawji/issues/66)) ([406b172](https://github.com/p5k369/grawji/commit/406b172f201aebefda19baadea2694604c31441e))
* **fileops, ui:** copy, move and trash RAFs from the filmstrip ([#65](https://github.com/p5k369/grawji/issues/65)) ([782c6d6](https://github.com/p5k369/grawji/commit/782c6d6af4964fd3b2f4a9e8ee1b4b33cf7f245d))
* **export, ui:** framing, clickable exports and size readout ([#64](https://github.com/p5k369/grawji/issues/64)) ([8bf7391](https://github.com/p5k369/grawji/commit/8bf7391fa4bb7c6e652b738fcde449e03903c2f4))
* **crop, ui:** store per-image EV in the sidecar ([#63](https://github.com/p5k369/grawji/issues/63)) ([a8855d3](https://github.com/p5k369/grawji/commit/a8855d3afb63903949a9830fe91796fd4733b96e))
* **crop, ui:** add crop/straighten editor with per-image sidecars ([#62](https://github.com/p5k369/grawji/issues/62)) ([dcc6d07](https://github.com/p5k369/grawji/commit/dcc6d07c3e1e56c0aa6c6db091ac6fcc59a06509))
* **core, ui:** enhance recipe handling and simplify preferences ([#59](https://github.com/p5k369/grawji/issues/59)) ([90c141a](https://github.com/p5k369/grawji/commit/90c141a79a46f571c72ddceb5588751b37726afa))
* **ui, core:** add zoom percentage readout and dynamic ceiling ([#57](https://github.com/p5k369/grawji/issues/57)) ([e43b4a6](https://github.com/p5k369/grawji/commit/e43b4a67e5f34d97b1af83ab00ac5ffafab5189d))
* **ui, core:** add FS dial support for compatible camera models ([#51](https://github.com/p5k369/grawji/issues/51)) ([241020e](https://github.com/p5k369/grawji/commit/241020ea82772fda28b6d93e7e7979887021f04b))
* **ui, core:** write recipes into camera custom banks ([#49](https://github.com/p5k369/grawji/issues/49)) ([d478a91](https://github.com/p5k369/grawji/commit/d478a913c10f0f7338194107a98edf7dc4aa5420))
* **tests:** refactor RAF parsing and enhance JPEG extraction logic ([#48](https://github.com/p5k369/grawji/issues/48)) ([0d0df74](https://github.com/p5k369/grawji/commit/0d0df740d2de5ed9ee945d191b30af9243cf699f))

### Bug Fixes

* **flatpak:** update pip install command to ignore already installed packages ([#84](https://github.com/p5k369/grawji/issues/84)) ([d7f19be](https://github.com/p5k369/grawji/commit/d7f19be2eb911c363c41bf4889d23dd7d2ac6896))
* **flatpak:** grant host write access so sidecars persist ([#83](https://github.com/p5k369/grawji/issues/83)) ([5509a6a](https://github.com/p5k369/grawji/commit/5509a6a4f5baea1dab6b396e7bc849738c94e4f9))
* **recipe, ui:** handle default names for unnamed banks ([#73](https://github.com/p5k369/grawji/issues/73)) ([295a034](https://github.com/p5k369/grawji/commit/295a0340c939b7197f706cf89241d998984aa532))

### Performance

* **camera:** use rawji's fast result poll ([#74](https://github.com/p5k369/grawji/issues/74)) ([969b435](https://github.com/p5k369/grawji/commit/969b43523ecd7aa0fabe1023cd4dbdd78ffddcb3))


## 0.2.0 (2026-07-08)

### Features

* **core:** add rawji camera adapter, load-once render-many ([#2](https://github.com/p5k369/grawji/pull/2))
* **ui, core:** add Monochromatic Color toning for B&W film simulations ([#37](https://github.com/p5k369/grawji/issues/37)) ([f789ba3](https://github.com/p5k369/grawji/commit/f789ba3d05b93c3b745d74076f18eadf596d4b03))
* **ui, core:** add freeform white balance temperature support ([#36](https://github.com/p5k369/grawji/issues/36)) ([4cbd05c](https://github.com/p5k369/grawji/commit/4cbd05c2f54cdc869d5a28136cfb3d63f3e33829))
* **ui, persistence:** add folder-tree expansion state and last image memory ([#35](https://github.com/p5k369/grawji/issues/35)) ([828285a](https://github.com/p5k369/grawji/commit/828285a9b17a910625cb05bd34d999a8bf238f10))
* **tests, ci:** add GUI smoke tests and pytest-xvfb integration ([#33](https://github.com/p5k369/grawji/issues/33)) ([d79fc57](https://github.com/p5k369/grawji/commit/d79fc57e6874318417c0268efc7ae4137ef351ee))
* **library, ui:** add folder support and baseline comparison ([#32](https://github.com/p5k369/grawji/issues/32)) ([1d7eaf0](https://github.com/p5k369/grawji/commit/1d7eaf0cfc2982efab4f93bcf5b898004a83b084))
* **batch-export, ui:** add batch-selection mode and folder memory ([#31](https://github.com/p5k369/grawji/issues/31)) ([d78257d](https://github.com/p5k369/grawji/commit/d78257d610fb80c02ba21c35dca06147bdd86f37))
* **templates, ui:** add issue templates and integrate report button ([#30](https://github.com/p5k369/grawji/issues/30)) ([1c9a368](https://github.com/p5k369/grawji/commit/1c9a368aaa956c870b27e2b11c1b3e9487986805))
* **ui, core:** add external RAF support and capability notifications ([#29](https://github.com/p5k369/grawji/issues/29)) ([02bbbf8](https://github.com/p5k369/grawji/commit/02bbbf8ace10a4f7d3592d405f7112e345812c6c))
* **release:** prepare v0.2.0 development release ([#28](https://github.com/p5k369/grawji/issues/28)) ([1d11f4a](https://github.com/p5k369/grawji/commit/1d11f4ab2c719787e054d00721c1c1d70a37e474))
* **docs, tools:** add contribution guidelines and hardware verification script ([35bc2bd](https://github.com/p5k369/grawji/commit/35bc2bd60001cd29d2dbf22192755309003fdda8))
* filmstrip cards, half-step tones, bookmarks, USB auto-recovery ([#25](https://github.com/p5k369/grawji/issues/25)) ([3080cee](https://github.com/p5k369/grawji/commit/3080cee47e69ce333429725373440f7f90be3abc))
* per-body capability table + corrected film simulation codes ([#24](https://github.com/p5k369/grawji/issues/24)) ([4f24589](https://github.com/p5k369/grawji/commit/4f24589019256d8e2a355912e9fbee25c8f1cf62))
* wire Clarity/FX Blue/grain size/smooth skin ([#23](https://github.com/p5k369/grawji/issues/23)) ([a859e65](https://github.com/p5k369/grawji/commit/a859e65a3c25a0fc4e8df5ee752c4dd07bc42bbd))
* **core, ui:** enhance batch export functionality and extend feature support ([#22](https://github.com/p5k369/grawji/issues/22)) ([95e7bce](https://github.com/p5k369/grawji/commit/95e7bcead89e6d0de021f3a032535712fe062d3d))
* **ui, core:** add histogram overlay and peek preview functionality ([#21](https://github.com/p5k369/grawji/issues/21)) ([bfcf928](https://github.com/p5k369/grawji/commit/bfcf92850faf755e3b7c6e2fc5ae4e4d95c5c1ff))
* **ui, core:** add recipe renaming and streamline preferences ([#20](https://github.com/p5k369/grawji/issues/20)) ([84ac7ee](https://github.com/p5k369/grawji/commit/84ac7ee0194ad828b6f464630f0b138c2a28f11e))
* **ui:** add navigator overlay and improve grid visuals ([#19](https://github.com/p5k369/grawji/issues/19)) ([ea1eb57](https://github.com/p5k369/grawji/commit/ea1eb57f56d518aa294d249e114a40103afb16a3))
* **ui, core:** add white-balance grid tinting preference and functionality ([#17](https://github.com/p5k369/grawji/issues/17)) ([182c724](https://github.com/p5k369/grawji/commit/182c724925da3f6f3ec3c8eddf93fa9088a2741a))
* **ui, core, flatpak:** enhance UX, expand features and improve folder handling ([#16](https://github.com/p5k369/grawji/issues/16)) ([02b8987](https://github.com/p5k369/grawji/commit/02b8987a9a758f0375c86cb97731f960e7fa469c))
* **build, ci:** add version consistency checks and release automation ([#14](https://github.com/p5k369/grawji/issues/14)) ([36883fb](https://github.com/p5k369/grawji/commit/36883fb1eef823be5835af559a995bf36e1878c9))
* **flatpak:** package grawji as a Flatpak ([#13](https://github.com/p5k369/grawji/issues/13)) ([ffc586c](https://github.com/p5k369/grawji/commit/ffc586cce6d4094bbf315ebc343d7a90264e185b))
* **recipes:** import/export X RAW Studio FP recipes, unify presets into recipes ([#12](https://github.com/p5k369/grawji/issues/12)) ([4ca394b](https://github.com/p5k369/grawji/commit/4ca394b20c9b534362c011d851b59aeca4ac71f3))
* **core, ui:** processor-aware tone ranges from the profile IOPCode ([#11](https://github.com/p5k369/grawji/issues/11)) ([018b9fb](https://github.com/p5k369/grawji/commit/018b9fbe0508358d4d1fd0ba84e36c76b572052e))
* **build, docs:** streamline setup with Makefile and simplify installation guides ([#10](https://github.com/p5k369/grawji/issues/10)) ([8c09691](https://github.com/p5k369/grawji/commit/8c09691b2172a0db7aa4648ba887adf4b840930e))
* **core, ui:** add noise reduction support to recipe controls ([#9](https://github.com/p5k369/grawji/issues/9)) ([b4743c4](https://github.com/p5k369/grawji/commit/b4743c42e0b30559d26e88cec97bf50d3dd7d795))
* **ui:** enhance recipe controls, thumbnail scaling, and camera support ([#8](https://github.com/p5k369/grawji/issues/8)) ([105c981](https://github.com/p5k369/grawji/commit/105c981cd119b267d62b03eb78be9c444c90d08d))
* **ui:** refine recipe controls and improve white balance adjustments ([#6](https://github.com/p5k369/grawji/issues/6)) ([3b48df9](https://github.com/p5k369/grawji/commit/3b48df9dd93212342ac80d5bd18960a9a2d6b952))
* **ui:** enhance filmstrip navigation and recipe controls ([#5](https://github.com/p5k369/grawji/issues/5)) ([d7bf526](https://github.com/p5k369/grawji/commit/d7bf5261ebd400b33498372d1539c5a258df1d31))
* **preview:** add CameraWorker for async camera operations ([#4](https://github.com/p5k369/grawji/issues/4)) ([dc85a9b](https://github.com/p5k369/grawji/commit/dc85a9b1b6d355c47aea431bd78a4ac2d806cf55))

### Bug Fixes

* **core:** adopt rawji's corrected d185 slot names ([7b65cf4](https://github.com/p5k369/grawji/commit/7b65cf4f4e8ace29e91551c9ea1dad096216cf12))
