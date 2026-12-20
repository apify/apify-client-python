# Changelog

All notable changes to this project will be documented in this file.

<!-- git-cliff-unreleased-start -->

## 3.6.2 - **not yet released**

### 🐛 Bug Fixes

- Send `pricing_infos` datetimes in ISO 8601 format ([#1307](https://github.com/apify/apify-client-python/pull/1307)) ([2a973d4](https://github.com/apify/apify-client-python/commit/2a973d4f17e31947e683ad8c280ccfde91ec103d)) by [@vdusek](https://github.com/vdusek)
- Send non-JSON values in `pricing_infos` as strings ([#1309](https://github.com/apify/apify-client-python/pull/1309)) ([af9d365](https://github.com/apify/apify-client-python/commit/af9d365cb7e59c958abba7481ced4742ff70f8f4)) by [@vdusek](https://github.com/vdusek)
- Do not shorten `expires_in` of signed storage URLs by 1 ms ([#1314](https://github.com/apify/apify-client-python/pull/1314)) ([a685332](https://github.com/apify/apify-client-python/commit/a685332cd6607e54f1404f1dc84a341e6f78b69e)) by [@vdusek](https://github.com/vdusek)

<!-- git-cliff-unreleased-end -->

## [3.6.1](https://github.com/apify/apify-client-python/releases/tag/v3.6.1) (2026-12-18)

### 🐛 Bug Fixes

- Keep `None` values of `task_input` in task update and create ([#1292](https://github.com/apify/apify-client-python/pull/1292)) ([748f96d](https://github.com/apify/apify-client-python/commit/748f96da40c508820ebd41ed8c19ce853982df60)) by [@youdie006](https://github.com/youdie006)
- Validate resource IDs when a resource client is created ([#1296](https://github.com/apify/apify-client-python/pull/1296)) ([ee1ca12](https://github.com/apify/apify-client-python/commit/ee1ca121430f84b8d23a276f86f9ee7a425cbe38)) by [@cobanfurkanx](https://github.com/cobanfurkanx), closes [#1178](https://github.com/apify/apify-client-python/issues/1178)
- Reject negative pagination arguments and client timeouts ([#1298](https://github.com/apify/apify-client-python/pull/1298)) ([2946e99](https://github.com/apify/apify-client-python/commit/2946e99a9b365696a8c5cdf0d9f3fa0ffbc6a5f6)) by [@vdusek](https://github.com/vdusek), closes [#1178](https://github.com/apify/apify-client-python/issues/1178)
- Send no body for a missing run input ([#1299](https://github.com/apify/apify-client-python/pull/1299)) ([76bb719](https://github.com/apify/apify-client-python/commit/76bb719ddf2b1b1ee94323369d062dd21906621e)) by [@barjin](https://github.com/barjin)

## [3.6.0](https://github.com/apify/apify-client-python/releases/tag/v3.6.0) (2026-12-02)

### 🚀 Features

- Expose request statistics via `ApifyClient.stats` ([#1228](https://github.com/apify/apify-client-python/pull/1228)) ([27a3f61](https://github.com/apify/apify-client-python/commit/27a3f61b3c614c4f78aaa28b7a94a63bbb6b193b)) by [@cobanfurkanx](https://github.com/cobanfurkanx), closes [#1175](https://github.com/apify/apify-client-python/issues/1175)
- Add `wait_for_finish` to run and build `get()` ([#1226](https://github.com/apify/apify-client-python/pull/1226)) ([e8c6ba6](https://github.com/apify/apify-client-python/commit/e8c6ba609da78810ccac1614ae878eaf10594e4b)) by [@dheerajitbhu](https://github.com/dheerajitbhu), closes [#1176](https://github.com/apify/apify-client-python/issues/1176)
- Add zstd request body compression ([#1218](https://github.com/apify/apify-client-python/pull/1218)) ([95a05a2](https://github.com/apify/apify-client-python/commit/95a05a2ffbf5375795929ff525acc1b324f36020)) by [@apify-factory](https://github.com/apify-factory)
- Support run log redirection in `TaskClient.call` ([#1252](https://github.com/apify/apify-client-python/pull/1252)) ([739f097](https://github.com/apify/apify-client-python/commit/739f0970d5eb0b047c32091c7468cfee45d6d749)) by [@Pijukatel](https://github.com/Pijukatel)
- Add `since` to streamed logs and reopen closed streams ([#1253](https://github.com/apify/apify-client-python/pull/1253)) ([9308782](https://github.com/apify/apify-client-python/commit/9308782c4cde8d1814d2d821186fbd2a233a3fbd)) by [@Pijukatel](https://github.com/Pijukatel)
- Retry unprocessed requests in `batch_add_requests` ([#1244](https://github.com/apify/apify-client-python/pull/1244)) ([3990028](https://github.com/apify/apify-client-python/commit/39900285e046960b7f249c84d5df8017d6331487)) by [@cobanfurkanx](https://github.com/cobanfurkanx), closes [#1134](https://github.com/apify/apify-client-python/issues/1134)
- Split Store search from the Store listing ([#1273](https://github.com/apify/apify-client-python/pull/1273)) ([9d9df3d](https://github.com/apify/apify-client-python/commit/9d9df3dc47da9fa93d8b38ff5f098f5e9c3a6e40)) by [@Pijukatel](https://github.com/Pijukatel), closes [#1270](https://github.com/apify/apify-client-python/issues/1270)

### 🐛 Bug Fixes

- Improve redirected log level guess and drain async logs on stop ([#1229](https://github.com/apify/apify-client-python/pull/1229)) ([d10a7d6](https://github.com/apify/apify-client-python/commit/d10a7d6cc10b043900059d9c7d0450785cdf58a4)) by [@pcbeingused33](https://github.com/pcbeingused33), closes [#1180](https://github.com/apify/apify-client-python/issues/1180)
- Raise `ResponseValidationError` on invalid API responses ([#1265](https://github.com/apify/apify-client-python/pull/1265)) ([ba00eeb](https://github.com/apify/apify-client-python/commit/ba00eeb878e95120ae2a22b9ee52f864bf5887a0)) by [@vdusek](https://github.com/vdusek), closes [#1170](https://github.com/apify/apify-client-python/issues/1170)
- Correct the Actor input type of `run_input` ([#1271](https://github.com/apify/apify-client-python/pull/1271)) ([87c6875](https://github.com/apify/apify-client-python/commit/87c68750a9bd168ea764b55505c4a16622a7c96a)) by [@vdusek](https://github.com/vdusek)

## [3.5.1](https://github.com/apify/apify-client-python/releases/tag/v3.5.1) (2026-11-11)

### 🐛 Bug Fixes

- Return JSON lines records as text in `get_record()` ([#1215](https://github.com/apify/apify-client-python/pull/1215)) ([eb8ded4](https://github.com/apify/apify-client-python/commit/eb8ded40d74d333de0187616a9c382c65af866ba)) by [@dheerajitbhu](https://github.com/dheerajitbhu), closes [#1140](https://github.com/apify/apify-client-python/issues/1140)
- Allow removing Actor build tags and clearing lists in `update()` ([#1221](https://github.com/apify/apify-client-python/pull/1221)) ([6f7375b](https://github.com/apify/apify-client-python/commit/6f7375bc2336bd55b8158ba5848abe2240c6a121)) by [@dheerajitbhu](https://github.com/dheerajitbhu), closes [#1136](https://github.com/apify/apify-client-python/issues/1136)
- Extend the request timeout by `wait_for_finish` in `start()` and `build()` ([#1225](https://github.com/apify/apify-client-python/pull/1225)) ([941d114](https://github.com/apify/apify-client-python/commit/941d1148732a6249c8984ce4680ad3530533e9ed)) by [@vdusek](https://github.com/vdusek), closes [#1132](https://github.com/apify/apify-client-python/issues/1132)
- Redirect streamed log lines without waiting for the next message ([#1219](https://github.com/apify/apify-client-python/pull/1219)) ([ef066f8](https://github.com/apify/apify-client-python/commit/ef066f84f6145b6b133b02bbfd1581d08e12c3e7)) by [@Pijukatel](https://github.com/Pijukatel)
- Add missing `parent_request_id` to `server().request` method ([#1214](https://github.com/apify/apify-client-python/pull/1214)) ([3c41109](https://github.com/apify/apify-client-python/commit/3c411094ddaa39c1fbe7dd51476e236007ce1ec3)) by [@janbuchar](https://github.com/janbuchar)


## [3.5.0](https://github.com/apify/apify-client-python/releases/tag/v3.5.0) (2026-11-09)

### 🚀 Features

- Add models for Actor OAuth, Git repositories and webhook integrations ([#1167](https://github.com/apify/apify-client-python/pull/1167)) ([4a3b30f](https://github.com/apify/apify-client-python/commit/4a3b30ffd09b219d8a4a739f715037de7c6680af)) by [@apify-service-account](https://github.com/apify-service-account)
- Add Server Actor support (formerly Actor Standby) ([#1153](https://github.com/apify/apify-client-python/pull/1153)) ([63bd448](https://github.com/apify/apify-client-python/commit/63bd448e1bfdfa668f96145c2f79cfd73d9ffe98)) by [@vdusek](https://github.com/vdusek), closes [#973](https://github.com/apify/apify-client-python/issues/973)
- Add `server_*` arguments and deprecate `actor_standby_*` ones ([#1202](https://github.com/apify/apify-client-python/pull/1202)) ([e8ef135](https://github.com/apify/apify-client-python/commit/e8ef135c0b690164cc949e7bfd0a2b5f965ec50a)) by [@vdusek](https://github.com/vdusek), closes [#1195](https://github.com/apify/apify-client-python/issues/1195)
- Add `server_tenancy` parameter to Actor create and update ([#1169](https://github.com/apify/apify-client-python/pull/1169)) ([d989d65](https://github.com/apify/apify-client-python/commit/d989d6508df648044504b6ee9343615ee5cf8428)) by [@janbuchar](https://github.com/janbuchar)
- Add `actor_path` to Actor version models ([#1210](https://github.com/apify/apify-client-python/pull/1210)) ([503d9d9](https://github.com/apify/apify-client-python/commit/503d9d914f6593fbaaa0456e9a9fab971f88f507)) by [@apify-service-account](https://github.com/apify-service-account)
- Support `actor_path` on Actor version create and update ([#1187](https://github.com/apify/apify-client-python/pull/1187)) ([b5b0e15](https://github.com/apify/apify-client-python/commit/b5b0e15ad7dca4eabdb6ae469f958dc71776bbcb)) by [@DaveHanns](https://github.com/DaveHanns), closes [#1186](https://github.com/apify/apify-client-python/issues/1186)

### 🐛 Bug Fixes

- Align key iteration timeout with key listing ([#1181](https://github.com/apify/apify-client-python/pull/1181)) ([6097ad3](https://github.com/apify/apify-client-python/commit/6097ad3182522f73485c7c1733ecb4400624f456)) by [@kocaemre](https://github.com/kocaemre), closes [#1173](https://github.com/apify/apify-client-python/issues/1173)
- Respect timeout when polling in `ActorClient.call()` and `TaskClient.call()` ([#1184](https://github.com/apify/apify-client-python/pull/1184)) ([a5a95d2](https://github.com/apify/apify-client-python/commit/a5a95d21b4feaacb41b9c6788a7f1fe17b26ce13)) by [@kocaemre](https://github.com/kocaemre), closes [#1171](https://github.com/apify/apify-client-python/issues/1171)
- Include request method and path in `ApifyApiError` messages ([#1185](https://github.com/apify/apify-client-python/pull/1185)) ([25a64b6](https://github.com/apify/apify-client-python/commit/25a64b63818d92888c9a3019636f924f5b16ace5)) by [@kocaemre](https://github.com/kocaemre), closes [#1177](https://github.com/apify/apify-client-python/issues/1177)
- Reject non-positive `expires_in` in signed public URLs ([#1182](https://github.com/apify/apify-client-python/pull/1182)) ([f6be852](https://github.com/apify/apify-client-python/commit/f6be852bf124f4ad3e340d25ace080b8a9770588)) by [@vdusek](https://github.com/vdusek)


## [3.4.0](https://github.com/apify/apify-client-python/releases/tag/v3.4.0) (2026-10-27)

### 🚀 Features

- Add support for Python 3.15 ([#1122](https://github.com/apify/apify-client-python/pull/1122)) ([ef8f088](https://github.com/apify/apify-client-python/commit/ef8f088c3d4fb5f6facfc2728343298464c5ecb6)) by [@vdusek](https://github.com/vdusek)
- Add a `user_agent_suffix` option ([#1145](https://github.com/apify/apify-client-python/pull/1145)) ([ecccadb](https://github.com/apify/apify-client-python/commit/ecccadb1cf0cab8d7e8e89bdb36e31a71ad12526)) by [@vdusek](https://github.com/vdusek), closes [#1148](https://github.com/apify/apify-client-python/issues/1148)
- Add `chunk_size` to collection `iterate()` methods ([#1146](https://github.com/apify/apify-client-python/pull/1146)) ([a4b6975](https://github.com/apify/apify-client-python/commit/a4b6975cd55cc71b19ca7e58d8ce1348513bc615)) by [@vdusek](https://github.com/vdusek), closes [#1149](https://github.com/apify/apify-client-python/issues/1149)
- Add missing optional parameters to resource clients ([#1144](https://github.com/apify/apify-client-python/pull/1144)) ([8b3c6f4](https://github.com/apify/apify-client-python/commit/8b3c6f4df2a5761e7cb882b792049d5be80a6bb7)) by [@vdusek](https://github.com/vdusek), closes [#1147](https://github.com/apify/apify-client-python/issues/1147)
- Allow passing `X-Actor-Request-ID` via `charge()` method ([#1155](https://github.com/apify/apify-client-python/pull/1155)) ([9f9b98a](https://github.com/apify/apify-client-python/commit/9f9b98a3d4d44927e1e42dffeacc9c9eb87e1315)) by [@vdusek](https://github.com/vdusek)

### 🐛 Bug Fixes

- Redirect the run log when the first log stream comes back empty ([#1084](https://github.com/apify/apify-client-python/pull/1084)) ([a370e7a](https://github.com/apify/apify-client-python/commit/a370e7a9db75053c2f65ad626ba1bcb67c4cf398)) by [@vdusek](https://github.com/vdusek)
- Allow `max_retries=0` to disable retries ([#1142](https://github.com/apify/apify-client-python/pull/1142)) ([3b128d1](https://github.com/apify/apify-client-python/commit/3b128d1f8481fdfe1107d7768b1dff9f9b80b94d)) by [@vdusek](https://github.com/vdusek), closes [#1139](https://github.com/apify/apify-client-python/issues/1139)
- Fetch the Actor from the API root in `get_streamed_log()` on `last_run()` clients ([#1143](https://github.com/apify/apify-client-python/pull/1143)) ([2b58a2b](https://github.com/apify/apify-client-python/commit/2b58a2ba26a920d1dab22accd4a783effaaabca6)) by [@vdusek](https://github.com/vdusek), closes [#1137](https://github.com/apify/apify-client-python/issues/1137)
- Append `/v2` to `api_url` only when it is missing ([#1141](https://github.com/apify/apify-client-python/pull/1141)) ([909d916](https://github.com/apify/apify-client-python/commit/909d916af870bace2ba1ca5787ea0dc147f419a1)) by [@vdusek](https://github.com/vdusek), closes [#1138](https://github.com/apify/apify-client-python/issues/1138)
- Add new error types and drop rental pricing fields from `CurrentPricingInfo` ([#1156](https://github.com/apify/apify-client-python/pull/1156)) ([a94d78a](https://github.com/apify/apify-client-python/commit/a94d78a7d796a03b7cbb26cff3cbb034f8a3340f)) by [@apify-service-account](https://github.com/apify-service-account)
- Add missing fields to the Actor definition model ([#1165](https://github.com/apify/apify-client-python/pull/1165)) ([4de7379](https://github.com/apify/apify-client-python/commit/4de73793f5c2aa03856feda5af6b32787f78f6e8)) by [@apify-service-account](https://github.com/apify-service-account)
- **deps:** Require `impit>=0.15.1` to drop the compromised emSign CA ([#1160](https://github.com/apify/apify-client-python/pull/1160)) ([6c4fd72](https://github.com/apify/apify-client-python/commit/6c4fd72fd885b2c40d3991f97113add2f4c20cce)) by [@Pijukatel](https://github.com/Pijukatel)
- **deps:** Drop the upper bound on `impit` ([#1163](https://github.com/apify/apify-client-python/pull/1163)) ([d1bc83a](https://github.com/apify/apify-client-python/commit/d1bc83af873b3bb945bd2865e61b3ffa1fd0123f)) by [@vdusek](https://github.com/vdusek)


## [3.3.0](https://github.com/apify/apify-client-python/releases/tag/v3.3.0) (2026-10-08)

### 🚀 Features

- Stream request bodies from files, iterables, and responses ([#1060](https://github.com/apify/apify-client-python/pull/1060)) ([9be215b](https://github.com/apify/apify-client-python/commit/9be215b23a13de0abc4a255a18450cc764e7a6c7)) by [@vdusek](https://github.com/vdusek), closes [#972](https://github.com/apify/apify-client-python/issues/972)
- Retry starting a run on memory and concurrent-runs limits ([#1081](https://github.com/apify/apify-client-python/pull/1081)) ([3dd8ca5](https://github.com/apify/apify-client-python/commit/3dd8ca5fe4d2537cb009cb310ba12b39927a9558)) by [@vdusek](https://github.com/vdusek), closes [#1071](https://github.com/apify/apify-client-python/issues/1071)
- Add live iteration over a run's dataset items ([#1079](https://github.com/apify/apify-client-python/pull/1079)) ([6aa8ead](https://github.com/apify/apify-client-python/commit/6aa8ead676a3520f6a418597eb62f319a3d19d30)) by [@vdusek](https://github.com/vdusek), closes [#1065](https://github.com/apify/apify-client-python/issues/1065)
- Add `max_total_charge_usd` to task `start()` and `call()` ([#1097](https://github.com/apify/apify-client-python/pull/1097)) ([966d3d6](https://github.com/apify/apify-client-python/commit/966d3d687d8d45737bf706fb13de379e682897d5)) by [@vdusek](https://github.com/vdusek), closes [#1096](https://github.com/apify/apify-client-python/issues/1096)
- Add missing Standby fields to Actor update and create ([#1107](https://github.com/apify/apify-client-python/pull/1107)) ([8dd5b67](https://github.com/apify/apify-client-python/commit/8dd5b678d1440143f47dc57e29d6a2ef251d041d)) by [@vdusek](https://github.com/vdusek), closes [#1101](https://github.com/apify/apify-client-python/issues/1101)
- Add `flatten` to dataset `stream_items` ([#1106](https://github.com/apify/apify-client-python/pull/1106)) ([1d1e9f6](https://github.com/apify/apify-client-python/commit/1d1e9f65e6fb6bf752f5dd552b9a2424c73f52fe)) by [@vdusek](https://github.com/vdusek), closes [#1100](https://github.com/apify/apify-client-python/issues/1100)
- Add `default_run_force_permission_level` to Actor update and create ([#1111](https://github.com/apify/apify-client-python/pull/1111)) ([dc30b12](https://github.com/apify/apify-client-python/commit/dc30b12f0f3b011619647f19ea2d423cc11145bd)) by [@vdusek](https://github.com/vdusek)

### 🐛 Bug Fixes

- Add missing `readme` field to `Profile` model ([#1086](https://github.com/apify/apify-client-python/pull/1086)) ([ae17148](https://github.com/apify/apify-client-python/commit/ae1714891c4f70d66ab4964c1783fee0a96776f1)) by [@apify-service-account](https://github.com/apify-service-account)
- Rename `build_tag` to `build` in `validate_input()` ([#1110](https://github.com/apify/apify-client-python/pull/1110)) ([0616e1a](https://github.com/apify/apify-client-python/commit/0616e1a0a5354f609eb5759f3729f6795a3192c4)) by [@vdusek](https://github.com/vdusek), closes [#1091](https://github.com/apify/apify-client-python/issues/1091)
- Type `example_run_input_body` as `str` ([#1105](https://github.com/apify/apify-client-python/pull/1105)) ([a1047fa](https://github.com/apify/apify-client-python/commit/a1047faee0c1065844b9639a47cb02422f9302ff)) by [@vdusek](https://github.com/vdusek), closes [#1102](https://github.com/apify/apify-client-python/issues/1102)
- Align model names with the renamed OpenAPI schemas ([#1098](https://github.com/apify/apify-client-python/pull/1098)) ([eeabbba](https://github.com/apify/apify-client-python/commit/eeabbba0d02b1ac810b7922e8670261a122ea741)) by [@vdusek](https://github.com/vdusek)
- Raise `InvalidResponseBodyError` for every unparsable response body ([#1109](https://github.com/apify/apify-client-python/pull/1109)) ([c8f8ea2](https://github.com/apify/apify-client-python/commit/c8f8ea253c43ea0dbcb8e54c0f01698f2c5e0a0c)) by [@vdusek](https://github.com/vdusek), closes [#1094](https://github.com/apify/apify-client-python/issues/1094)

### ⚡ Performance

- Default gzip compression quality to 6 ([#1099](https://github.com/apify/apify-client-python/pull/1099)) ([00cfb65](https://github.com/apify/apify-client-python/commit/00cfb658c19645886adaca68b26f71867e0a6826)) by [@vdusek](https://github.com/vdusek), closes [#1095](https://github.com/apify/apify-client-python/issues/1095)


## [3.2.1](https://github.com/apify/apify-client-python/releases/tag/v3.2.1) (2026-09-25)

### 🐛 Bug Fixes

- Stop dataset iterators from skipping items when unwind is used ([#1059](https://github.com/apify/apify-client-python/pull/1059)) ([8e30197](https://github.com/apify/apify-client-python/commit/8e301977ecb80b7c01251cacf071a3f6201469ba)) by [@vdusek](https://github.com/vdusek), closes [#1058](https://github.com/apify/apify-client-python/issues/1058)
- Keep a failing background watcher from breaking a successful Actor call ([#1027](https://github.com/apify/apify-client-python/pull/1027)) ([efc009d](https://github.com/apify/apify-client-python/commit/efc009d78f08d3a03a10db386201e48e45d01c2d)) by [@vdusek](https://github.com/vdusek)
- Make `JsonSerializable` type alias read-only ([#1072](https://github.com/apify/apify-client-python/pull/1072)) ([bd82a26](https://github.com/apify/apify-client-python/commit/bd82a2645d3c64f0e4a30de3a016c16d92d48340)) by [@Pijukatel](https://github.com/Pijukatel)


## [3.2.0](https://github.com/apify/apify-client-python/releases/tag/v3.2.0) (2026-09-03)

### 🚀 Features

- Add Actor task publication endpoints ([#985](https://github.com/apify/apify-client-python/pull/985)) ([139a426](https://github.com/apify/apify-client-python/commit/139a42691c6d8aae4ccff02911b554da6ccc8a4a)) by [@apify-service-account](https://github.com/apify-service-account)
- Unify the request pipeline across HTTP clients ([#1022](https://github.com/apify/apify-client-python/pull/1022)) ([00ce055](https://github.com/apify/apify-client-python/commit/00ce055ac6a6868a4e654f1e4bf14f5e77d7631d)) by [@vdusek](https://github.com/vdusek)
- Add HTTPX-based HTTP client ([#1004](https://github.com/apify/apify-client-python/pull/1004)) ([19509a2](https://github.com/apify/apify-client-python/commit/19509a254eea656ffee959499ed99257259233f0)) by [@vdusek](https://github.com/vdusek)

### 🐛 Bug Fixes

- Require `unique_key` and `url` in `RequestBase`, add `RequestWithoutId` ([#1030](https://github.com/apify/apify-client-python/pull/1030)) ([28efd13](https://github.com/apify/apify-client-python/commit/28efd1388d18ab20ae95da24af415cdad3aae152)) by [@apify-service-account](https://github.com/apify-service-account)
- Drop `pricing_infos` from `CreateActorRequest` and clarify `apify_margin_percentage` docs ([#1031](https://github.com/apify/apify-client-python/pull/1031)) ([ebeda95](https://github.com/apify/apify-client-python/commit/ebeda95cdec93f0b7405d9ecf65f04d4d5636737)) by [@apify-service-account](https://github.com/apify-service-account)
- Percent-encode caller-supplied URL path segments ([#1025](https://github.com/apify/apify-client-python/pull/1025)) ([3e333a0](https://github.com/apify/apify-client-python/commit/3e333a0ec27be660fb025c8daab92d6a3a1648d5)) by [@vdusek](https://github.com/vdusek)
- Send request queue write fields under the names the API declares ([#1026](https://github.com/apify/apify-client-python/pull/1026)) ([3b6e96e](https://github.com/apify/apify-client-python/commit/3b6e96e7e2e88c98c959de77dd219fe8785ae0f0)) by [@vdusek](https://github.com/vdusek)
- Prevent losing a status message when redirecting Actor run logs ([#1036](https://github.com/apify/apify-client-python/pull/1036)) ([dba6aba](https://github.com/apify/apify-client-python/commit/dba6aba9088f69819c83190883c6e8ccd14b474d)) by [@vdusek](https://github.com/vdusek)
- Loosen `StoreListActor.picture_url` to `str` and add new API error type ([#1038](https://github.com/apify/apify-client-python/pull/1038)) ([a098dd5](https://github.com/apify/apify-client-python/commit/a098dd523ffa2037127ba22a096201587e61146e)) by [@apify-service-account](https://github.com/apify-service-account)
- Accept task input lists, omitted run and private user fields, and datetime usage dates ([#1041](https://github.com/apify/apify-client-python/pull/1041)) ([6a218f8](https://github.com/apify/apify-client-python/commit/6a218f803527e9b6104fc772247d09d847f075c9)) by [@apify-service-account](https://github.com/apify-service-account)
- Update `impit` to `~=0.14.0` ([#1044](https://github.com/apify/apify-client-python/pull/1044)) ([779b17f](https://github.com/apify/apify-client-python/commit/779b17f3c7e79592a5533fe257c4aad9eb9c12b3)) by [@renovate](https://github.com/apps/renovate)
- Name the extra to install in optional-dependency import errors ([#1046](https://github.com/apify/apify-client-python/pull/1046)) ([56bca2a](https://github.com/apify/apify-client-python/commit/56bca2a2a9abe8f9617b87d92126b1a84560c8aa)) by [@vdusek](https://github.com/vdusek)
- Add the description field to Actor task models ([#1049](https://github.com/apify/apify-client-python/pull/1049)) ([89ac756](https://github.com/apify/apify-client-python/commit/89ac756dbe40a66fd2ecbe6e577c20e32f23f026)) by [@apify-service-account](https://github.com/apify-service-account)


## [3.1.3](https://github.com/apify/apify-client-python/releases/tag/v3.1.3) (2026-08-18)

### 🐛 Bug Fixes

- Require `value` in `EnvVarRequest` and allow null error messages in request dicts ([#1001](https://github.com/apify/apify-client-python/pull/1001)) ([4540199](https://github.com/apify/apify-client-python/commit/45401992edd31f2f4273eed5549fd9615226f17b)) by [@apify-service-account](https://github.com/apify-service-account)
- Warn when a requested timeout is capped at `timeout_max` ([#962](https://github.com/apify/apify-client-python/pull/962)) ([4281530](https://github.com/apify/apify-client-python/commit/4281530f0637215d00c2cb186c7917a5742e0bb8)) by [@vdusek](https://github.com/vdusek)
- Do not mask unrelated import errors when guarding optional dependencies ([#1009](https://github.com/apify/apify-client-python/pull/1009)) ([f57e9e7](https://github.com/apify/apify-client-python/commit/f57e9e7338503d700f0b675ae7097a369e65734f)) by [@vdusek](https://github.com/vdusek)
- Keep `HttpResponse` isinstance checks from consuming streamed responses ([#1010](https://github.com/apify/apify-client-python/pull/1010)) ([8a2bb7b](https://github.com/apify/apify-client-python/commit/8a2bb7bfb9e0078e1d1633e567760bb431ef60b4)) by [@vdusek](https://github.com/vdusek)
- Fail fast on transport errors a retry cannot fix ([#1019](https://github.com/apify/apify-client-python/pull/1019)) ([ab63eff](https://github.com/apify/apify-client-python/commit/ab63effe9da2ee0ef60729c10ee3b132d85cb60b)) by [@vdusek](https://github.com/vdusek)
- Classify and retry failures while reading a streamed error body ([#1020](https://github.com/apify/apify-client-python/pull/1020)) ([2760aa6](https://github.com/apify/apify-client-python/commit/2760aa67c7b2acc61cc69996f412120fabccc3d4)) by [@vdusek](https://github.com/vdusek)


## [3.1.2](https://github.com/apify/apify-client-python/releases/tag/v3.1.2) (2026-08-10)

### 🐛 Bug Fixes

- Read file-like KVS values before upload and reject unencodable ones ([#965](https://github.com/apify/apify-client-python/pull/965)) ([064b5cc](https://github.com/apify/apify-client-python/commit/064b5cccbce8b585f58271b089e4987c6559a7d8)) by [@vdusek](https://github.com/vdusek)
- Respect caller-supplied `Content-Encoding` for pre-compressed request bodies ([#997](https://github.com/apify/apify-client-python/pull/997)) ([b5541c9](https://github.com/apify/apify-client-python/commit/b5541c919923f69d537b4062e21c1f3c46396c7a)) by [@vdusek](https://github.com/vdusek), closes [#996](https://github.com/apify/apify-client-python/issues/996)

### ⚡ Performance

- Skip request-body compression for already-compressed content types ([#987](https://github.com/apify/apify-client-python/pull/987)) ([808bdde](https://github.com/apify/apify-client-python/commit/808bdde06ed1befe9d30bede0f947320240747a6)) by [@vdusek](https://github.com/vdusek)
- Skip request-body compression for small payloads ([#988](https://github.com/apify/apify-client-python/pull/988)) ([6bd31b2](https://github.com/apify/apify-client-python/commit/6bd31b2abb840ea9af1efc98bf984c85b8510ce3)) by [@vdusek](https://github.com/vdusek), closes [#934](https://github.com/apify/apify-client-python/issues/934)


## [3.1.1](https://github.com/apify/apify-client-python/releases/tag/v3.1.1) (2026-08-03)

### 🐛 Bug Fixes

- Add missing `cannot-monetize-without-payout-billing-info` error code ([#960](https://github.com/apify/apify-client-python/pull/960)) ([c1bffc6](https://github.com/apify/apify-client-python/commit/c1bffc6e9f67a8358769591006f46bb2831594d8)) by [@apify-service-account](https://github.com/apify-service-account)
- Normalize query params in dataset `create_items_public_url` ([#963](https://github.com/apify/apify-client-python/pull/963)) ([c3ecaa9](https://github.com/apify/apify-client-python/commit/c3ecaa96a43415d70d71c27e7dd177e9992c84e4)) by [@vdusek](https://github.com/vdusek)
- Keep pagination iterators advancing past fully-filtered pages ([#964](https://github.com/apify/apify-client-python/pull/964)) ([2e7f75c](https://github.com/apify/apify-client-python/commit/2e7f75ca951f2b7b59c319badd6e024d47fe67f1)) by [@vdusek](https://github.com/vdusek)


## [3.1.0](https://github.com/apify/apify-client-python/releases/tag/v3.1.0) (2026-07-20)

### 🚀 Features

- Add request body compression with optional `brotli` ([#927](https://github.com/apify/apify-client-python/pull/927)) ([a8a393b](https://github.com/apify/apify-client-python/commit/a8a393bfcca01c8396b461036a9978fa5b28e6bf)) by [@mixalturek](https://github.com/mixalturek), closes [#942](https://github.com/apify/apify-client-python/issues/942)

### 🐛 Bug Fixes

- Offload async request body compression to a worker thread ([#950](https://github.com/apify/apify-client-python/pull/950)) ([7ac3885](https://github.com/apify/apify-client-python/commit/7ac3885826f0010df63eee9f1d30b5aed825872e)) by [@vdusek](https://github.com/vdusek)
- Propagate `last_run` status/origin filters to chained storage clients ([#954](https://github.com/apify/apify-client-python/pull/954)) ([fe24058](https://github.com/apify/apify-client-python/commit/fe24058bb29ed6e2f42ae754dce3f15e5f6628e6)) by [@vdusek](https://github.com/vdusek)
- Propagate API token to custom HTTP clients ([#956](https://github.com/apify/apify-client-python/pull/956)) ([ded0852](https://github.com/apify/apify-client-python/commit/ded0852ffb420055e04141eb2a46d2766c77f890)) by [@vdusek](https://github.com/vdusek)
- Make `batch_add_requests` split batches by serialized payload size ([#953](https://github.com/apify/apify-client-python/pull/953)) ([2adf515](https://github.com/apify/apify-client-python/commit/2adf515d3e8db47b7f75d69931580ab9269cb2e3)) by [@vdusek](https://github.com/vdusek)


## [3.0.6](https://github.com/apify/apify-client-python/releases/tag/v3.0.6) (2026-07-13)

### 🐛 Bug Fixes

- Relax constraints on generated models based on updated specification ([#936](https://github.com/apify/apify-client-python/pull/936)) ([a02247e](https://github.com/apify/apify-client-python/commit/a02247e817fd801c315d2848d3000af904deb95f)) by [@apify-service-account](https://github.com/apify-service-account)
- Relax enum validation to tolerate unknown API values ([#941](https://github.com/apify/apify-client-python/pull/941)) ([587baa7](https://github.com/apify/apify-client-python/commit/587baa77e023d7ba925a7d4eecaff58da3b55237)) by [@vdusek](https://github.com/vdusek), closes [#931](https://github.com/apify/apify-client-python/issues/931)
- Relax required stats fields (compute units, counts) to optional ([#947](https://github.com/apify/apify-client-python/pull/947)) ([46f1286](https://github.com/apify/apify-client-python/commit/46f1286773740867b2d44a0d330e898d7d46f732)) by [@apify-service-account](https://github.com/apify-service-account)
- Prevent Actor log-streaming thread from crashing on stream timeout ([#944](https://github.com/apify/apify-client-python/pull/944)) ([24dd614](https://github.com/apify/apify-client-python/commit/24dd614bd083a93735a12dccb4b7b1588e87f3ec)) by [@vdusek](https://github.com/vdusek), closes [#945](https://github.com/apify/apify-client-python/issues/945)


## [3.0.5](https://github.com/apify/apify-client-python/releases/tag/v3.0.5) (2026-07-08)

### 🐛 Bug Fixes

- Relax model validation constraints for `Plan` and `StoreListActor` ([#910](https://github.com/apify/apify-client-python/pull/910)) ([7a5b157](https://github.com/apify/apify-client-python/commit/7a5b157a20a1c6d04175a8f33d3f048af3ab5f9d)) by [@apify-service-account](https://github.com/apify-service-account)
- Add missing `EventData` fields and new error type ([#917](https://github.com/apify/apify-client-python/pull/917)) ([93566b8](https://github.com/apify/apify-client-python/commit/93566b883b269d1f7fb098c51c0677cd10ebcc7d)) by [@apify-service-account](https://github.com/apify-service-account)
- Add missing `MCP` to `RunOrigin` enum ([#929](https://github.com/apify/apify-client-python/pull/929)) ([3536c18](https://github.com/apify/apify-client-python/commit/3536c183adf495c26e65d50fd12fbdf584819a07)) by [@apify-service-account](https://github.com/apify-service-account)


## [3.0.4](https://github.com/apify/apify-client-python/releases/tag/v3.0.4) (2026-06-26)

### 🐛 Bug Fixes

- Fix casing in `isAtHome` in `User-Agent` header ([#903](https://github.com/apify/apify-client-python/pull/903)) ([1e50374](https://github.com/apify/apify-client-python/commit/1e50374e91bc39282bc724f77770963a14e051eb)) by [@Pijukatel](https://github.com/Pijukatel)
- Update `impit` to `~=0.13.0` ([#871](https://github.com/apify/apify-client-python/pull/871)) ([8dffe34](https://github.com/apify/apify-client-python/commit/8dffe34defbcd7b7c4a9cba9a1e1a2751c0096cd)) by [@renovate](https://github.com/apps/renovate)
- Remove unused `run-failed` and `run-timeout-exceeded` error models ([#900](https://github.com/apify/apify-client-python/pull/900)) ([8c48a06](https://github.com/apify/apify-client-python/commit/8c48a06395fc000ec1df15ccd27cc79d5a2dc46b)) by [@apify-service-account](https://github.com/apify-service-account)


## [3.0.3](https://github.com/apify/apify-client-python/releases/tag/v3.0.3) (2026-06-18)

### 🐛 Bug Fixes

- Include all supported fields for ad-hoc webhooks ([#855](https://github.com/apify/apify-client-python/pull/855)) ([6eb267d](https://github.com/apify/apify-client-python/commit/6eb267dbe620cb9d864c2390a84dfeb851cecc7c)) by [@apify-service-account](https://github.com/apify-service-account)
- Only log any error that happens during log redirection ([#866](https://github.com/apify/apify-client-python/pull/866)) ([a2cc987](https://github.com/apify/apify-client-python/commit/a2cc987b6d1ef1d06b37a179876b12ee4f739f5f)) by [@Pijukatel](https://github.com/Pijukatel), closes [#864](https://github.com/apify/apify-client-python/issues/864)


## [3.0.2](https://github.com/apify/apify-client-python/releases/tag/v3.0.2) (2026-05-26)

### 🐛 Bug Fixes

- Add missing response fields returned by the live API ([#821](https://github.com/apify/apify-client-python/pull/821)) ([e794411](https://github.com/apify/apify-client-python/commit/e794411dd3935cd09941096abc9767f33c4a4cf9)) by [@apify-service-account](https://github.com/apify-service-account)
- Prevent `StreamedLog` `stop()` from hanging on a silent stream ([#825](https://github.com/apify/apify-client-python/pull/825)) ([c15cb1b](https://github.com/apify/apify-client-python/commit/c15cb1bb2702120dd6fabe154a4b3d879248aafa)) by [@vdusek](https://github.com/vdusek)
- Flush `StreamedLogAsync` tail when `stop()` cancels the task ([#754](https://github.com/apify/apify-client-python/pull/754)) ([ea23338](https://github.com/apify/apify-client-python/commit/ea2333822937c4ad9b72fbba63e6fd7b52343055)) by [@vdusek](https://github.com/vdusek)


## [3.0.1](https://github.com/apify/apify-client-python/releases/tag/v3.0.1) (2026-05-22)

### 🐛 Bug Fixes

- Add new API error codes and drop obsolete `UnknownBuildTagError` model ([#813](https://github.com/apify/apify-client-python/pull/813)) ([d1e2020](https://github.com/apify/apify-client-python/commit/d1e202087a37e6ab5048b0b8724cc73a3769ea8e)) by [@apify-service-account](https://github.com/apify-service-account)
- Add support for tiered pricing in Actor charge events ([#818](https://github.com/apify/apify-client-python/pull/818)) ([c3ea8c1](https://github.com/apify/apify-client-python/commit/c3ea8c10ae1d606fd3954177b690703f220ae857)) by [@apify-service-account](https://github.com/apify-service-account), closes [#811](https://github.com/apify/apify-client-python/issues/811)
- Allow 128MB memory limits and add `CI` to `RunOrigin` in models ([#819](https://github.com/apify/apify-client-python/pull/819)) ([01eb993](https://github.com/apify/apify-client-python/commit/01eb9934467e17e669c51d1c1e6f7e0bce1a608e)) by [@apify-service-account](https://github.com/apify-service-account)


## [3.0.0](https://github.com/apify/apify-client-python/releases/tag/v3.0.0) (2026-05-20)

- Check out the [Upgrading guide](https://docs.apify.com/api/client/python/docs/upgrading/upgrading-to-v3) to ensure a smooth update.

### 🚀 Features

- [**breaking**] Introduce fully typed clients ([#604](https://github.com/apify/apify-client-python/pull/604)) ([81ee194](https://github.com/apify/apify-client-python/commit/81ee1943b400b49797868fe4dfa52d1662e09370)) by [@vdusek](https://github.com/vdusek), closes [#21](https://github.com/apify/apify-client-python/issues/21), [#481](https://github.com/apify/apify-client-python/issues/481)
- [**breaking**] Introduce tiered timeout system with per-endpoint configuration ([#653](https://github.com/apify/apify-client-python/pull/653)) ([723ec6e](https://github.com/apify/apify-client-python/commit/723ec6e5954474767a5ecbf4902d9b62f7d214f8)) by [@vdusek](https://github.com/vdusek)
- [**breaking**] Generate `Literal` type aliases instead of `StrEnum` classes ([#759](https://github.com/apify/apify-client-python/pull/759)) ([2bf5a75](https://github.com/apify/apify-client-python/commit/2bf5a75f38a74a48c5c9a9682d9eaf330da27935)) by [@vdusek](https://github.com/vdusek), closes [#576](https://github.com/apify/apify-client-python/issues/576)
- Make HTTP client pluggable with abstract base classes ([#641](https://github.com/apify/apify-client-python/pull/641)) ([5ae33a0](https://github.com/apify/apify-client-python/commit/5ae33a0a801fdacd0c456a8630fea053f9df6550)) by [@vdusek](https://github.com/vdusek), closes [#416](https://github.com/apify/apify-client-python/issues/416)
- Accept Pydantic models as alternatives to dicts in resource client methods ([#663](https://github.com/apify/apify-client-python/pull/663)) ([b778c20](https://github.com/apify/apify-client-python/commit/b778c2040228ff9f5a97765de10535cec3f0353e)) by [@vdusek](https://github.com/vdusek), closes [#421](https://github.com/apify/apify-client-python/issues/421)
- Add `ownership` parameter to storage collection listing methods ([#696](https://github.com/apify/apify-client-python/pull/696)) ([51a92a3](https://github.com/apify/apify-client-python/commit/51a92a31dac5dd433acfaea76155011d0892d8c8)) by [@nmanerikar](https://github.com/nmanerikar)
- Add `filter` and `cursor` parameters to `list_requests` method ([#743](https://github.com/apify/apify-client-python/pull/743)) ([3445ff7](https://github.com/apify/apify-client-python/commit/3445ff74e61d5f1f9a964f2ee3c14d198298f709)) by [@mvolfik](https://github.com/mvolfik)
- Add `ApifyApiError` subclasses grouped by HTTP status ([#737](https://github.com/apify/apify-client-python/pull/737)) ([a6daff7](https://github.com/apify/apify-client-python/commit/a6daff754e5e1af8a6230f4c504db24a246c734f)) by [@vdusek](https://github.com/vdusek), closes [#423](https://github.com/apify/apify-client-python/issues/423)
- Generate `TypedDict` types for input-side models ([#738](https://github.com/apify/apify-client-python/pull/738)) ([2fd66d0](https://github.com/apify/apify-client-python/commit/2fd66d0adf253dff470f40d0bfdbc620da0ed608)) by [@vdusek](https://github.com/vdusek), closes [#666](https://github.com/apify/apify-client-python/issues/666)
- Add `iterate` methods for paginated collections ([#771](https://github.com/apify/apify-client-python/pull/771)) ([3f3129c](https://github.com/apify/apify-client-python/commit/3f3129c729791d0e012070a77d7245b44a1f1180)) by [@Pijukatel](https://github.com/Pijukatel), closes [#539](https://github.com/apify/apify-client-python/issues/539)
- Accept camelCase keys in input `TypedDict`s ([#793](https://github.com/apify/apify-client-python/pull/793)) ([7a579bf](https://github.com/apify/apify-client-python/commit/7a579bf2083e93092cfa5ba411c1c38d5cba2085)) by [@vdusek](https://github.com/vdusek), closes [#756](https://github.com/apify/apify-client-python/issues/756)
- Expose `WebhooksList` and `JsonSerializable` from public types module ([#800](https://github.com/apify/apify-client-python/pull/800)) ([104011c](https://github.com/apify/apify-client-python/commit/104011c28bc08197d61e384126a4403acc3579f1)) by [@vdusek](https://github.com/vdusek)

### 🐛 Bug Fixes

- Prevent `_prepare_request_call` from mutating caller's headers dict ([#746](https://github.com/apify/apify-client-python/pull/746)) ([d553162](https://github.com/apify/apify-client-python/commit/d5531621535f5a491be5b5791ea4b80e46de1405)) by [@vdusek](https://github.com/vdusek)
- Don't block `StatusMessageWatcher` exit with 6s sleep on exception ([#753](https://github.com/apify/apify-client-python/pull/753)) ([48f5037](https://github.com/apify/apify-client-python/commit/48f50378e92e2058ff8e5aaba45ef9e3a6e5f081)) by [@vdusek](https://github.com/vdusek)
- Treat naive datetime query params as UTC ([#752](https://github.com/apify/apify-client-python/pull/752)) ([9ab096a](https://github.com/apify/apify-client-python/commit/9ab096a7453080a3079c7459079f99a30bd6a7cb)) by [@vdusek](https://github.com/vdusek)
- Raise `NotFoundError` on ambiguous 404 responses ([#755](https://github.com/apify/apify-client-python/pull/755)) ([701185e](https://github.com/apify/apify-client-python/commit/701185e6e8a98f0b14d83cab10139f1e19be3f47)) by [@vdusek](https://github.com/vdusek)
- Correct deadline logic in `_wait_for_finish` ([#749](https://github.com/apify/apify-client-python/pull/749)) ([fd0663e](https://github.com/apify/apify-client-python/commit/fd0663e22b31ddd289325146c9750ff07c068d6b)) by [@vdusek](https://github.com/vdusek)
- Preserve `count=0` in `RunClient`'s `charge` ([#751](https://github.com/apify/apify-client-python/pull/751)) ([0a8942c](https://github.com/apify/apify-client-python/commit/0a8942c3a5728689e28e0273938a3509ebb5f58d)) by [@vdusek](https://github.com/vdusek)

### 🚜 Refactor

- [**breaking**] Update default timeout tiers on non-storage resource clients ([#664](https://github.com/apify/apify-client-python/pull/664)) ([0b35bbe](https://github.com/apify/apify-client-python/commit/0b35bbe212a8a64c5aea5d5d813315252760b055)) by [@vdusek](https://github.com/vdusek)
- [**breaking**] Mark secondary arguments as keyword-only ([#766](https://github.com/apify/apify-client-python/pull/766)) ([4ca99fd](https://github.com/apify/apify-client-python/commit/4ca99fd6a442ad12adbdfc866e72543c0feaf96b)) by [@vdusek](https://github.com/vdusek)
- [**breaking**] Remove deprecated APIs ([#799](https://github.com/apify/apify-client-python/pull/799)) ([6e5df35](https://github.com/apify/apify-client-python/commit/6e5df3595e5f858d944887445a9019dea1008e97)) by [@vdusek](https://github.com/vdusek)

### ⚙️ Miscellaneous Tasks

- [**breaking**] Drop support for Python 3.10 ([#636](https://github.com/apify/apify-client-python/pull/636)) ([7895a4e](https://github.com/apify/apify-client-python/commit/7895a4e60145f490911044da4aa7e3c1c424d416)) by [@vdusek](https://github.com/vdusek)


## [2.5.1](https://github.com/apify/apify-client-python/releases/tag/v2.5.1) (2026-05-20)

### 🐛 Bug Fixes

- Use `DeprecationWarning` for deprecated methods and arguments ([#802](https://github.com/apify/apify-client-python/pull/802)) ([0d91e12](https://github.com/apify/apify-client-python/commit/0d91e129014369534a9a37078f90c8f81f8236a6)) by [@vdusek](https://github.com/vdusek)


## [2.5.0](https://github.com/apify/apify-client-python/releases/tag/v2.5.0) (2026-02-18)

### 🚀 Features

- Add `headers` argument to allow setting additional user headers ([#601](https://github.com/apify/apify-client-python/pull/601)) ([9e3ec03](https://github.com/apify/apify-client-python/commit/9e3ec03d8873acbbb809d5acc392c8df27981b88)) by [@Mantisus](https://github.com/Mantisus)

### 🐛 Bug Fixes

- Prevent infinite loop in `_wait_for_finish` on persistent 404s ([#619](https://github.com/apify/apify-client-python/pull/619)) ([00e8621](https://github.com/apify/apify-client-python/commit/00e86213227631b9ea3d39e8f9d736e9a9b028f1)) by [@vdusek](https://github.com/vdusek)
- Remove erroneous `async` keyword from sync `ActorClient.default_build` ([#620](https://github.com/apify/apify-client-python/pull/620)) ([b2b1103](https://github.com/apify/apify-client-python/commit/b2b110364ddd97640268fe6b6727273d0e1739d5)) by [@vdusek](https://github.com/vdusek)
- Use explicit `None` checks for client config to respect zero values ([#623](https://github.com/apify/apify-client-python/pull/623)) ([416fd98](https://github.com/apify/apify-client-python/commit/416fd98d54b5ba9535afe157dcc354464c902ed5)) by [@vdusek](https://github.com/vdusek)
- Correct boolean parsing of pagination `desc` header in `list_items` ([#621](https://github.com/apify/apify-client-python/pull/621)) ([9ca9d44](https://github.com/apify/apify-client-python/commit/9ca9d4415f287705b0eb2528b69fa31232090691)) by [@vdusek](https://github.com/vdusek)
- Retry on all `impit.HTTPError` exceptions, not just specific subclasses ([#624](https://github.com/apify/apify-client-python/pull/624)) ([03b0e9c](https://github.com/apify/apify-client-python/commit/03b0e9c8c82ae58e17c6e068c149aedff178c397)) by [@vdusek](https://github.com/vdusek)


## [2.4.1](https://github.com/apify/apify-client-python/releases/tag/v2.4.1) (2026-01-30)

### 🐛 Bug Fixes

- Only include Actor standby when at least one field is provided ([#597](https://github.com/apify/apify-client-python/pull/597)) ([7112c09](https://github.com/apify/apify-client-python/commit/7112c09ceab0d87a0bd0caecabea634c70f63b8c)) by [@vdusek](https://github.com/vdusek), closes [#595](https://github.com/apify/apify-client-python/issues/595)
- Add missing `tagged_builds` parameter to Actor update method ([#596](https://github.com/apify/apify-client-python/pull/596)) ([6210e80](https://github.com/apify/apify-client-python/commit/6210e80fc5037d57c969a16458c13b68b61ddd07)) by [@vdusek](https://github.com/vdusek), closes [#585](https://github.com/apify/apify-client-python/issues/585)


## [2.4.0](https://github.com/apify/apify-client-python/releases/tag/v2.4.0) (2026-01-09)

### 🚀 Features

- Expose `actorPermissionLevel` in Actor client ([#553](https://github.com/apify/apify-client-python/pull/553)) ([198e2ca](https://github.com/apify/apify-client-python/commit/198e2cad0d9b79a599a678285420e7dc7026ef00)) by [@stepskop](https://github.com/stepskop)

### 🐛 Bug Fixes

- Fetch key-value store records as attachments ([#573](https://github.com/apify/apify-client-python/pull/573)) ([f5d2941](https://github.com/apify/apify-client-python/commit/f5d2941f27a3fa926e9edcc3b29cb62f1e8534e4)) by [@mvolfik](https://github.com/mvolfik)
- Fix force permissions serialization for Actor calls ([#575](https://github.com/apify/apify-client-python/pull/575)) ([4a763f6](https://github.com/apify/apify-client-python/commit/4a763f6076a5b097765ecbe642e0ffc619e123d3)) by [@vdusek](https://github.com/vdusek)


## [2.3.0](https://github.com/apify/apify-client-python/releases/tag/v2.3.0) (2025-11-13)

### 🚀 Features

- Add support for Python 3.14 ([#520](https://github.com/apify/apify-client-python/pull/520)) ([68ebbd9](https://github.com/apify/apify-client-python/commit/68ebbd9162f076a20a4a02dd1ebe0dac7ece696a)) by [@vdusek](https://github.com/vdusek)
- Add signature arguments for dataset and kvs methods ([#530](https://github.com/apify/apify-client-python/pull/530)) ([10d1e45](https://github.com/apify/apify-client-python/commit/10d1e45c727cd0cc9324dca70755d8fd61c67f74)) by [@Pijukatel](https://github.com/Pijukatel), closes [#517](https://github.com/apify/apify-client-python/issues/517)

### 🐛 Bug Fixes

- Update impit to fix rare `JSONDecodeError` ([#536](https://github.com/apify/apify-client-python/pull/536)) ([c0b9096](https://github.com/apify/apify-client-python/commit/c0b90967a085307f08e455c860f990f824ce87e2)) by [@Pijukatel](https://github.com/Pijukatel)


## [2.2.1](https://github.com/apify/apify-client-python/releases/tag/v2.2.1) (2025-10-20)

### 🐛 Bug Fixes

- Move restart on error Actor option to Run options ([#508](https://github.com/apify/apify-client-python/pull/508)) ([8f73420](https://github.com/apify/apify-client-python/commit/8f73420ba2b9f2045bfdf3a224b6573ca2941b85)) by [@DaveHanns](https://github.com/DaveHanns)


## [2.2.0](https://github.com/apify/apify-client-python/releases/tag/v2.2.0) (2025-10-13)

### 🚀 Features

- Add `KeyValueStoreClient(Async).get_record_public_url` ([#506](https://github.com/apify/apify-client-python/pull/506)) ([6417d26](https://github.com/apify/apify-client-python/commit/6417d26f90af2113247b73a42a5909510a3a1a16)) by [@Pijukatel](https://github.com/Pijukatel), closes [#497](https://github.com/apify/apify-client-python/issues/497)
- Add `started_before` and `started_after` to run list ([#513](https://github.com/apify/apify-client-python/pull/513)) ([3aaa056](https://github.com/apify/apify-client-python/commit/3aaa056a651f773638b6847c846117365bae6309)) by [@danpoletaev](https://github.com/danpoletaev)


## [2.1.0](https://github.com/apify/apify-client-python/releases/tag/v2.1.0) (2025-09-15)

### 🚀 Features

- Add `forcePermissionLevel` run option ([#498](https://github.com/apify/apify-client-python/pull/498)) ([b297523](https://github.com/apify/apify-client-python/commit/b2975233c30f47883dbcfc716fc6bb77ce388306)) by [@tobice](https://github.com/tobice)

### 🐛 Bug Fixes

- Casing in `exclusiveStartKey` API param ([#495](https://github.com/apify/apify-client-python/pull/495)) ([5e96f71](https://github.com/apify/apify-client-python/commit/5e96f71cc6d3290d161fa46fc8cd9adef478088e)) by [@barjin](https://github.com/barjin), closes [#484](https://github.com/apify/apify-client-python/issues/484)
- Presigned resource urls shouldn't follow base url ([#500](https://github.com/apify/apify-client-python/pull/500)) ([b224218](https://github.com/apify/apify-client-python/commit/b2242185f7eb0891bda29c361c7f5cf6f7dcba20)) by [@Pijukatel](https://github.com/Pijukatel), closes [#496](https://github.com/apify/apify-client-python/issues/496)


## [2.0.0](https://github.com/apify/apify-client-python/releases/tag/v2.0.0) (2025-08-15)

- Check out the [Upgrading guide](https://docs.apify.com/api/client/python/docs/upgrading/upgrading-to-v2) to ensure a smooth update.

### 🚀 Features

- Extend status parameter to an array of possible statuses ([#455](https://github.com/apify/apify-client-python/pull/455)) ([76f6769](https://github.com/apify/apify-client-python/commit/76f676973d067ce8af398d8e6ceea55595da5ecf)) by [@JanHranicky](https://github.com/JanHranicky)
- Expose `apify_client.errors` module ([#468](https://github.com/apify/apify-client-python/pull/468)) ([c0cc147](https://github.com/apify/apify-client-python/commit/c0cc147fd0c5a60e5a025db6b6c761e811efe1da)) by [@Mantisus](https://github.com/Mantisus), closes [#158](https://github.com/apify/apify-client-python/issues/158)
- Add `dataset.create_items_public_url` and `key_value_store.create_keys_public_url` ([#453](https://github.com/apify/apify-client-python/pull/453)) ([2b1e110](https://github.com/apify/apify-client-python/commit/2b1e1104c15c987b0024010df41d6d356ea37dd3)) by [@danpoletaev](https://github.com/danpoletaev)

### ⚙️ Miscellaneous Tasks

- [**breaking**] Bump minimum Python version to 3.10 ([#469](https://github.com/apify/apify-client-python/pull/469)) ([92b4789](https://github.com/apify/apify-client-python/commit/92b47895eb48635e2d573b99d59bb077999c5b27)) by [@vdusek](https://github.com/vdusek)

### 🚜 Refactor

- [**breaking**] Remove support for passing a single string to the `unwind` parameter in `DatasetClient` ([#467](https://github.com/apify/apify-client-python/pull/467)) ([e8aea2c](https://github.com/apify/apify-client-python/commit/e8aea2c8f3833082bf78562f3fa981a1f8e88b26)) by [@Mantisus](https://github.com/Mantisus), closes [#255](https://github.com/apify/apify-client-python/issues/255)
- [**breaking**] Remove deprecated constant re-exports from `consts.py` ([#466](https://github.com/apify/apify-client-python/pull/466)) ([7731f0b](https://github.com/apify/apify-client-python/commit/7731f0b3a4ca8c99be9392517d36f841cb293ed5)) by [@Mantisus](https://github.com/Mantisus), closes [#163](https://github.com/apify/apify-client-python/issues/163)
- [**breaking**] Replace `httpx` HTTP client with `impit` ([#456](https://github.com/apify/apify-client-python/pull/456)) ([1df6792](https://github.com/apify/apify-client-python/commit/1df6792386398b28eb565dfbc58c7eba13f451a4)) by [@Mantisus](https://github.com/Mantisus)
- [**breaking**] Remove deprecated `as_bytes` and `as_file` parameters from `KeyValueStoreClient.get_record` ([#463](https://github.com/apify/apify-client-python/pull/463)) ([b880231](https://github.com/apify/apify-client-python/commit/b88023125a41d02f95f687b8fd6090e7080efe3e)) by [@Mantisus](https://github.com/Mantisus)
- [**breaking**] Remove `parse_response` arg from the `call` method ([#462](https://github.com/apify/apify-client-python/pull/462)) ([840d51a](https://github.com/apify/apify-client-python/commit/840d51af12a7e53decf9d3294d0e0c3c848e9c08)) by [@Mantisus](https://github.com/Mantisus), closes [#166](https://github.com/apify/apify-client-python/issues/166)


## [1.12.2](https://github.com/apify/apify-client-python/releases/tag/v1.12.2) (2025-08-08)

### 🐛 Bug Fixes

- Fix API error with stream ([#459](https://github.com/apify/apify-client-python/pull/459)) ([0c91ca5](https://github.com/apify/apify-client-python/commit/0c91ca516a01a6fca7bc8fa07f7bf9c15c75bf9d)) by [@Pijukatel](https://github.com/Pijukatel)


## [1.12.1](https://github.com/apify/apify-client-python/releases/tag/v1.12.1) (2025-07-30)

### 🐛 Bug Fixes

- Restrict `apify-shared` version ([#447](https://github.com/apify/apify-client-python/pull/447)) ([22cd220](https://github.com/apify/apify-client-python/commit/22cd220e8f22af01f5fdfcedc684015c006b6fe6)) by [@vdusek](https://github.com/vdusek)


## [1.12.0](https://github.com/apify/apify-client-python/releases/tag/v1.12.0) (2025-06-26)

### 🚀 Features

- Allow sorting of Actors collection ([#422](https://github.com/apify/apify-client-python/pull/422)) ([df6e47d](https://github.com/apify/apify-client-python/commit/df6e47d3b72e0aa5563f1ece7abc9d9da50b77a2)) by [@protoss70](https://github.com/protoss70)
- Add `KeyValueStoreClient.record_exists` ([#427](https://github.com/apify/apify-client-python/pull/427)) ([519529b](https://github.com/apify/apify-client-python/commit/519529b01895958aa33516d8ec4853290c388d05)) by [@janbuchar](https://github.com/janbuchar)

### 🐛 Bug Fixes

- Enable to add headers template in webhooks created dynamically ([#419](https://github.com/apify/apify-client-python/pull/419)) ([b84d1ec](https://github.com/apify/apify-client-python/commit/b84d1ec0491ad2623defcfba5fe1aa06274cf533)) by [@gaelloyoly](https://github.com/gaelloyoly)
- Rename `sortBy` parameters option ([#426](https://github.com/apify/apify-client-python/pull/426)) ([a270409](https://github.com/apify/apify-client-python/commit/a2704095928651bf183743bf85fb365c65480d80)) by [@protoss70](https://github.com/protoss70)


## [1.11.0](https://github.com/apify/apify-client-python/releases/tag/v1.11.0) (2025-06-13)

### 🚀 Features

- Add `validate_input` endpoint ([#396](https://github.com/apify/apify-client-python/pull/396)) ([1c5bf85](https://github.com/apify/apify-client-python/commit/1c5bf8550ffd91b94ea83694f7c933cf2767fadc)) by [@Pijukatel](https://github.com/Pijukatel), closes [#151](https://github.com/apify/apify-client-python/issues/151)
- Add list kv store keys by collection or prefix ([#397](https://github.com/apify/apify-client-python/pull/397)) ([6747c20](https://github.com/apify/apify-client-python/commit/6747c201cd654953a97a4c3fe8256756eb7568c7)) by [@MFori](https://github.com/MFori)
- Add redirected Actor logs ([#403](https://github.com/apify/apify-client-python/pull/403)) ([fd02cd8](https://github.com/apify/apify-client-python/commit/fd02cd8726f1664677a47dcb946a0186080d7839)) by [@Pijukatel](https://github.com/Pijukatel), closes [#402](https://github.com/apify/apify-client-python/issues/402)
- Add `unlock_requests` method to `RequestQueue` clients ([#408](https://github.com/apify/apify-client-python/pull/408)) ([d4f0018](https://github.com/apify/apify-client-python/commit/d4f00186016fab4e909a7886467e619b23e627e5)) by [@drobnikj](https://github.com/drobnikj)
- Add `StatusMessageWatcher` ([#407](https://github.com/apify/apify-client-python/pull/407)) ([a535512](https://github.com/apify/apify-client-python/commit/a53551217b62a2a6ca2ccbc81130043560fbc475)) by [@Pijukatel](https://github.com/Pijukatel), closes [#404](https://github.com/apify/apify-client-python/issues/404)


## [1.10.0](https://github.com/apify/apify-client-python/releases/tag/v1.10.0) (2025-04-29)

### 🚀 Features

- Add support for general resource access ([#394](https://github.com/apify/apify-client-python/pull/394)) ([cc79c30](https://github.com/apify/apify-client-python/commit/cc79c30a7d0b57d21a5fc7efb94c08cc4035c8b4)) by [@tobice](https://github.com/tobice)


## [1.9.4](https://github.com/apify/apify-client-python/releases/tag/v1.9.4) (2025-04-24)

### 🐛 Bug Fixes

- `default_build()` returns `BuildClient` ([#389](https://github.com/apify/apify-client-python/pull/389)) ([8149052](https://github.com/apify/apify-client-python/commit/8149052a97032f1336147a48c8a8f6cd5e076b95)) by [@danpoletaev](https://github.com/danpoletaev)


## [1.9.3](https://github.com/apify/apify-client-python/releases/tag/v1.9.3) (2025-04-14)

### 🚀 Features

- Add `maxItems` and `maxTotalChargeUsd` to `resurrect` ([#360](https://github.com/apify/apify-client-python/pull/360)) ([a020807](https://github.com/apify/apify-client-python/commit/a0208073ef93804358e4377959a56d8342f83447)) by [@novotnyj](https://github.com/novotnyj)
- Add get default build method ([#385](https://github.com/apify/apify-client-python/pull/385)) ([f818b95](https://github.com/apify/apify-client-python/commit/f818b95fec1c4e57e98b28ad0b2b346ee2f64602)) by [@danpoletaev](https://github.com/danpoletaev)


## [1.9.2](https://github.com/apify/apify-client-python/releases/tag/v1.9.2) (2025-02-14)

### 🐛 Bug Fixes

- Add missing PPE-related Actor parameters ([#351](https://github.com/apify/apify-client-python/pull/351)) ([75b1c6c](https://github.com/apify/apify-client-python/commit/75b1c6c4d26c21d69ce10ef4424c6ba458bd5a33)) by [@janbuchar](https://github.com/janbuchar)


## [1.9.1](https://github.com/apify/apify-client-python/releases/tag/v1.9.1) (2025-02-07)

### 🐛 Bug Fixes

- Add `stats` attribute for `ApifyClientAsync` ([#348](https://github.com/apify/apify-client-python/pull/348)) ([6631f8c](https://github.com/apify/apify-client-python/commit/6631f8ccbd56107647a6b886ddcd5cbae378069d)) by [@Mantisus](https://github.com/Mantisus)
- Fix return type of charge API call ([#350](https://github.com/apify/apify-client-python/pull/350)) ([28102fe](https://github.com/apify/apify-client-python/commit/28102fe42039df2f1f2bb3c4e4aa652e37933456)) by [@janbuchar](https://github.com/janbuchar)


## [1.9.0](https://github.com/apify/apify-client-python/releases/tag/v1.9.0) (2025-02-04)

### 🚀 Features

- Add `user.update_limits` ([#279](https://github.com/apify/apify-client-python/pull/279)) ([7aed9c9](https://github.com/apify/apify-client-python/commit/7aed9c928958831168ac8d293538d6fd3adbc5e5)) by [@MFori](https://github.com/MFori), closes [#329](https://github.com/apify/apify-client-python/issues/329)
- Add charge method to the run client for "pay per event" ([#304](https://github.com/apify/apify-client-python/pull/304)) ([3bd6bbb](https://github.com/apify/apify-client-python/commit/3bd6bbb86d2b777863f0c3d0459b61da9a7f15ff)) by [@Jkuzz](https://github.com/Jkuzz)
- Add error data to `ApifyApiError` ([#314](https://github.com/apify/apify-client-python/pull/314)) ([df2398b](https://github.com/apify/apify-client-python/commit/df2398b51d774c5f8653a80f83b320d0f5394dde)) by [@Pijukatel](https://github.com/Pijukatel), closes [#306](https://github.com/apify/apify-client-python/issues/306)
- Add GET: `dataset.statistics` ([#324](https://github.com/apify/apify-client-python/pull/324)) ([19ea4ad](https://github.com/apify/apify-client-python/commit/19ea4ad46068520885bd098739a9b64d1f17e1fc)) by [@MFori](https://github.com/MFori)
- Add `get_open_api_specification` method to `BuildClient` ([#336](https://github.com/apify/apify-client-python/pull/336)) ([9ebcedb](https://github.com/apify/apify-client-python/commit/9ebcedbaede53add167f1c51ec6196e793e67917)) by [@danpoletaev](https://github.com/danpoletaev)
- Add rate limit statistics ([#343](https://github.com/apify/apify-client-python/pull/343)) ([f35c68f](https://github.com/apify/apify-client-python/commit/f35c68ff824ce83bf9aca893589381782a1a48c7)) by [@Mantisus](https://github.com/Mantisus)


## [1.8.1](https://github.com/apify/apify-client-python/releases/tag/v1.8.1) (2024-09-17)

### 🐛 Bug Fixes

- Batch add requests can handle more than 25 requests ([#268](https://github.com/apify/apify-client-python/pull/268)) ([9110ee0](https://github.com/apify/apify-client-python/commit/9110ee08954762aed00ac09cd042e802c1d041f7)) by [@vdusek](https://github.com/vdusek), closes [#264](https://github.com/apify/apify-client-python/issues/264)


## [1.8.0](https://github.com/apify/apify-client-python/releases/tag/v1.8.0) (2024-08-30)

- Drop support for Python 3.8

### 🚀 Features

- Adds `headers_template` to `webhooks` and `webhooks_collection` ([#239](https://github.com/apify/apify-client-python/pull/239)) ([6dbd781](https://github.com/apify/apify-client-python/commit/6dbd781d24d9deb6a7669193ce4d5a4190fe5026)) by [@jakerobers](https://github.com/jakerobers)
- Add Actor standby ([#248](https://github.com/apify/apify-client-python/pull/248)) ([dd4bf90](https://github.com/apify/apify-client-python/commit/dd4bf9072a4caa189af5f90e513e37df325dc929)) by [@jirimoravcik](https://github.com/jirimoravcik)
- Allow passing list of fields to `unwind` parameter ([#256](https://github.com/apify/apify-client-python/pull/256)) ([036b455](https://github.com/apify/apify-client-python/commit/036b455c51243e0ef81cb74a44fe670abc085ce7)) by [@fnesveda](https://github.com/fnesveda)


## [1.7.1](https://github.com/apify/apify-client-python/releases/tag/v1.7.1) (2024-07-11)

### 🐛 Bug Fixes

- Fix breaking change (sync -> async) in 1.7.0
- Fix getting storages of last run


## [1.7.0](https://github.com/apify/apify-client-python/releases/tag/v1.7.0) (2024-05-20)

### 🐛 Bug Fixes

- Fix abort of last task run
- Fix abort of last Actor run
- `ActorClient`'s and `TaskClient`'s `last_run` methods are asynchronous


## [1.6.4](https://github.com/apify/apify-client-python/releases/tag/v1.6.4) (2024-02-27)

### 🚀 Features

- Add `monthlyUsage()` and `limits()` methods to `UserClient`


## [1.6.3](https://github.com/apify/apify-client-python/releases/tag/v1.6.3) (2024-02-16)

### 🚀 Features

- Add `log()` method to `BuildClient`


## [1.6.2](https://github.com/apify/apify-client-python/releases/tag/v1.6.2) (2024-01-08)

### ⚙️ Miscellaneous Tasks

- Relative imports were replaced for absolute imports


## [1.6.1](https://github.com/apify/apify-client-python/releases/tag/v1.6.1) (2023-12-11)

### 🐛 Bug Fixes

- Fix `_BaseHTTPClient._parse_params()` method to ensure correct conversion of API list parameters


## [1.6.0](https://github.com/apify/apify-client-python/releases/tag/v1.6.0) (2023-11-16)

### ⚙️ Miscellaneous Tasks

- Migrate from Autopep8 and Flake8 to Ruff


## [1.5.0](https://github.com/apify/apify-client-python/releases/tag/v1.5.0) (2023-10-18)

### 🚀 Features

- Add support for Python 3.12
- Add DELETE to Actor runs
- Add DELETE to Actor builds

### ⚙️ Miscellaneous Tasks

- Rewrite documentation publication to use Docusaurus
- Remove PR Toolkit workflow


## [1.4.1](https://github.com/apify/apify-client-python/releases/tag/v1.4.1) (2023-09-06)

### 🚀 Features

- Add `StoreCollectionClient` for listing Actors in the Apify Store
- Add support for specifying the `max_items` parameter for pay-per result Actors and their runs

### ⚙️ Miscellaneous Tasks

- Improve logging of HTTP requests
- Remove `pytest-randomly` Pytest plugin


## [1.4.0](https://github.com/apify/apify-client-python/releases/tag/v1.4.0) (2023-08-23)

### 🚀 Features

- Add `RunClient.reboot` method to reboot Actor runs

### ⚙️ Miscellaneous Tasks

- Simplify code via `flake8-simplify`
- Unify indentation in configuration files


## [1.3.1](https://github.com/apify/apify-client-python/releases/tag/v1.3.1) (2023-07-28)

### ⚙️ Miscellaneous Tasks

- Start importing general constants and utilities from the `apify-shared` library


## [1.3.0](https://github.com/apify/apify-client-python/releases/tag/1.3.0) (2023-07-24)

### 🚀 Features

- Add `list_and_lock_head`, `delete_request_lock`, `prolong_request_lock` methods to `RequestQueueClient`
- Add `batch_add_requests`, `batch_delete_requests`, `list_requests` methods `RequestQueueClient`


## [1.2.2](https://github.com/apify/apify-client-python/releases/tag/v1.2.2) (2023-05-31)

### 🐛 Bug Fixes

- Fix encoding webhook lists in request parameters


## [1.2.1](https://github.com/apify/apify-client-python/releases/tag/v1.2.1) (2023-05-23)

### 🐛 Bug Fixes

- Relax dependency requirements to improve compatibility with other libraries


## [1.2.0](https://github.com/apify/apify-client-python/releases/tag/v1.2.0) (2023-05-23)

### 🚀 Features

- Add option to change the build, memory limit and timeout when resurrecting a run

### ⚙️ Miscellaneous Tasks

- Update dependencies


## [1.1.1](https://github.com/apify/apify-client-python/releases/tag/v1.1.1) (2023-05-05)

### ⚙️ Miscellaneous Tasks

- Change GitHub workflows to use new secrets


## [1.1.0](https://github.com/apify/apify-client-python/releases/tag/v1.1.0) (2023-05-05)

### 🚀 Features

- Add support for `is_status_message_terminal` flag in Actor run status message update

### ⚙️ Miscellaneous Tasks

- Switch from `setup.py` to `pyproject.toml` for specifying project setup


## [1.0.0](https://github.com/apify/apify-client-python/releases/tag/v1.0.0) (2023-03-13)

### ⚙️ Miscellaneous Tasks

- [**breaking**] Drop support for Python 3.7, add support for Python 3.11
- [**breaking**] Unify methods for streaming resources
- [**breaking**] Switch underlying HTTP library from `requests` to `httpx`

### 🚀 Features

- Add support for asynchronous usage via `ApifyClientAsync`
- Add configurable socket timeout for requests to the Apify API
- Add `py.typed` file to signal type checkers that this package is typed
- Add method to update status message for a run
- Add option to set up webhooks for Actor builds
- Add logger with basic debugging info
- Add support for `schema` parameter in `get_or_create` method for datasets and key-value stores
- Add support for `title` parameter in task and schedule methods
- Add `x-apify-workflow-key` header support
- Add support for `flatten` and `view` parameters in dataset items methods
- Add support for `origin` parameter in Actor/task run methods
- Add clients for Actor version environment variables

### 🐛 Bug Fixes

- Disallow `NaN` and `Infinity` values in JSONs sent to the Apify API

### ⚙️ Miscellaneous Tasks

- Simplify retrying with exponential backoff
- Improve checks for "not found" errors
- Simplify flake8 config
- Update development dependencies
- Simplify development scripts
- Update GitHub Actions versions to fix deprecations
- Unify unit test style
- Unify preparing resource representation
- Update output management in GitHub Workflows to fix deprecations
- Improve type hints across codebase
- Add option to manually publish the package with a workflow dispatch
- Add `pre-commit` to run code quality checks before committing
- Convert `unittest`-style tests to `pytest`-style tests
- Backport project setup improvements from `apify-sdk-python`


## [0.6.0](https://github.com/apify/apify-client-python/releases/tag/v0.6.0) (2022-06-27)

### 🚜 Refactor

- Drop support for single-file Actors

### ⚙️ Miscellaneous Tasks

- Update dependencies
- Fix some lint issues in shell scripts and `setup.py`
- Add Python 3.10 to unit test roster


## [0.5.0](https://github.com/apify/apify-client-python/releases/tag/v0.5.0) (2021-09-16)

### 🚜 Refactor

- Improve retrying broken API server connections

### 🐛 Bug Fixes

- Fix timeout value in actively waiting for a run to finish

### ⚙️ Miscellaneous Tasks

- Update development dependencies


## [0.4.0](https://github.com/apify/apify-client-python/releases/tag/v0.4.0) (2021-09-07)

### 🚜 Refactor

- Improve handling of `Enum` arguments
- Improve support for storing more data types in key-value stores

### 🐛 Bug Fixes

- Fix values of some `ActorJobStatus` `Enum` members


## [0.3.0](https://github.com/apify/apify-client-python/releases/tag/v0.3.0) (2021-08-26)

### 🚀 Features

- Add the `test()` method to the webhook client
- Add support for indicating the pagination direction in the `ListPage` objects

### 🚜 Refactor

- Improve support for storing more data types in datasets

### 🐛 Bug Fixes

- Fix return type in the `DatasetClient.list_items()` method docs

### ⚙️ Miscellaneous Tasks

- Add human-friendly names to the jobs in GitHub Action workflows
- Update development dependencies


## [0.2.0](https://github.com/apify/apify-client-python/releases/tag/v0.2.0) (2021-08-09)

### 🚀 Features

- Add the `gracefully` parameter to the "Abort run" method

### 🚜 Refactor

- Replace `base_url` with `api_url` in the client constructor to enable easier passing of the API server url from environment variables available to Actors on the Apify platform

### ⚙️ Miscellaneous Tasks

- Change tags for Actor images with this client on Docker Hub to be aligned with the Apify SDK Node.js images
- Update the `requests` dependency to 2.26.0
- Update development dependencies


## [0.1.0](https://github.com/apify/apify-client-python/releases/tag/v0.1.0) (2021-08-02)

### 🚜 Refactor

- Methods using specific option values for arguments now use well-defined and documented `Enum`s for those arguments instead of generic strings
- Make the submodule `apify_client.consts` containing those `Enum`s available

### ⚙️ Miscellaneous Tasks

- Update development dependencies
- Enforce unified use of single quotes and double quotes
- Add repository dispatch to build Actor images with this client when publishing a new version


## [0.0.1](https://github.com/apify/apify-client-python/releases/tag/v0.0.1) (2021-05-13)

- Initial release of the package.
