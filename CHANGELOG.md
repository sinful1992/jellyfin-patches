# Changelog

Releases of the local Jellyfin fork. Each entry is one built,
gated and smoke-tested image.

## 12.4-p7 — 2026-12-31 (task 293), live 14:00 UTC

Two fixes and a newer base image, picked in task 293 (team repo task293/server.md). Patches 0001-0033 unchanged.

### Fixed
- A player that vanishes without a stop no longer brings back an old position or watched mark. The server ends such a session 5 to 10 minutes after its last report, and used to save that report's position again, over anything done since: played further on another device, or marked as watched or unwatched. Every progress report already saves its position, so an idle stop now only ends the session and still sends the stop event (patch 0034, ours; upstream PR #18998 works on the same fault). Tests: 6 (4 fail without it).
- A conversion that cannot start (file missing or storage away for a moment) no longer leaves its request open for ever, which made every later request of the same play session wait without an answer (patch 0035, upstream PR #19075, not merged upstream yet). Tests: 2 (both fail without it).

### Changed
- Base image `12.4ubu2604-ls66` instead of ls57: jellyfin-ffmpeg 8.1.4 instead of 8.1.3, plus Ubuntu package updates. Jellyfin itself, the web client and all 415 DLLs are identical in both.

Checks on v12.4 + 0001-0035: Api.Tests 246/246, Controller.Tests 254/254, MediaEncoding.Tests 109/110 (1 skipped upstream), Server.Implementations.Tests 1111/1123 (12 skipped upstream), Server.Integration.Tests 129/132 (3 skipped upstream).

Image `jellyfin-patched:12.4-p7` (8b562f326b53): smoke test passed, the same 6 DLLs replaced as in p6. `tools/runtime-test-p7.py <image> <port> <failedstart|idle>` on p6 and p7 in throwaway containers:
- failedstart: with the file away both answer HTTP 500; the retry, and a request with the file back, get no answer in 25 s on p6 and an answer in 0.3 s or less on p7.
- idle (sessions ended after 602 s): p6 changed 4 of 6 films (marked watched, marked unwatched, played on elsewhere, and one with only a start report, which became watched); p7 changed none. A normal stop is saved on both, and both log all 8 stops.
- `runtime-test-p5.py` and `runtime-test-p6.py` give the p5 and p6 results on p7. H.264 conversion on the Intel GPU works as before.

## 12.4-p6 — 2026-12-20 (task 272), live 23:47 UTC

One fix, for Dolby Vision on films the server repacks (team repo task272/dv-server.md, USER Yes #19349). Patches 0001-0032 unchanged.

### Fixed
- A TV that plays only the HDR10 part of a Dolby Vision film no longer gets the Dolby Vision label on a repacked stream. Before, any range type starting with DOVI counted, and the app from upstream PR #6062 lists DOVIWithHDR10/HLG/SDR on every HDR10 TV, so its player would take the H.264 entry and the server would convert the whole film. The label now needs the exact `DOVI` entry, like upstream's own checks (patch 0033, ours). Tests: 22 (9 fail without it).

## 12.4-p5 — 2026-12-20 (task 271)

Three small fixes, picked in task 271 (team repo task271/server.md, USER Yes #19296). Patches 0001-0029 unchanged.

### Fixed
- Video that could fail to start when the server converts its sound: in fMP4 the first audio time was below zero, which media3 before 1.12 refuses. fMP4 now uses `make_non_negative`; MPEG-TS is unchanged (patch 0030, upstream PR #18820, not merged upstream yet). Tests: 6 command line cases (4 fail without it).
- The health check of Radarr, Sonarr and Lidarr no longer sets off a refresh of the whole library (patch 0031, ours). Tests: 8 cases (4 fail without it).
- The speed test sends exactly the number of bytes asked for, so apps no longer measure too low a speed (patch 0032, one part of upstream #18285 c431334b99). Tests: 6 (all fail without it).

Checks on v12.4 + 0001-0032: Api.Tests 222/222, Controller.Tests 254/254, MediaEncoding.Tests 109/110 (1 skipped upstream), Server.Implementations.Tests 1105/1117 (12 skipped upstream), Server.Integration.Tests 129/132 (3 skipped upstream).

Image `jellyfin-patched:12.4-p5` (0acabd660cd4) built from 917dda3: smoke test passed, all 101 shared assembly versions match the base, the same 6 DLLs replaced as in p4. `tools/runtime-test-p5.py <image> <port>` run on p4 and p5 in throwaway containers: first fMP4 audio time -2048 -> 0 with the video moved by the same 43 ms, MPEG-TS and later start points unchanged; the three write-test files refresh the library on p4 and not on p5, another .txt file still does; speed test 3000000 -> 4194304 on p4, 3000000 on p5.

Deployed 2026-12-20 16:37 UTC (USER Yes #19304, ada review agree #19301). Start 13.5 s, 0 [ERR]. On the live server: speed test exact; a DTS film and an E-AC3 film with sound converted to AAC started in 1.7 s or less as fMP4 and as MPEG-TS, first fMP4 times all zero or above. Rollback: `image: jellyfin-patched:12.4-p4` in ~/media/docker-compose.yml (backup .bak-p4-task271), same `up -d --no-deps jellyfin`; p5 has no DB change.

## 12.4-p4 — 2026-11-30 (task 208)

Upstream fixes plus our own, picked in task 208 (team repo task208/server.md, plan #15605, USER Yes #15607). Patches 0001-0020 unchanged (regenerated byte-identical).

### Fixed
- An older plugin version that a newer one superseded is no longer set back to Active by the catalog refresh, so only one copy loads (live: Intro Skipper 12.0.6.0 and 12.0.8.0 were both Active). Superseded versions are also skipped as update candidates (patch 0021, upstream #18773 ce2884c0ef). Tests: PluginManagerTests 2.
- ffprobe is killed when a metadata probe is cancelled or returns bad output, instead of being left running (patch 0022, upstream #18761 51a3e2d462).
- HLS: a segment that is already on disk is served at once instead of waiting behind a pending request for a later segment (patch 0024, upstream #18409 ed38b70f18). Patch 0023 makes our binge-ahead lookup (patch 0012) tolerate a request with no service provider, which the upstream tests use. Tests: DynamicHlsSegmentTests 7.
- A request the client closed (a seek or stop aborting the pending HLS segment) is logged at Debug and gets no error response, instead of `[ERR] ExceptionMiddleware: "A task was canceled"` (patch 0025, ours; 3 such lines in the logs 11-20..11-30). Only when the exception is a cancellation AND the request was aborted; server-side timeouts still log as errors. Tests: ExceptionMiddlewareTests 5 (2 fail without it).

### Security
- Playlist items the user cannot access are hidden from playlist listings and item counts (patch 0026, upstream PR #18569 dcd7de2a2f, not merged upstream yet). Patch 0028 moves the playlist move index math into a helper with an exhaustive test: 2,815 moves including hidden entries (2 tests, fail without it).
- SVG data URI validation bypasses closed (patch 0027, upstream PR #18570 d44cf5c864, not merged upstream yet). Patch 0029 adds 2 bypass tests of ours: gzip behind a non-SVG content type, and a percent-escaped comment.

### Build
- build.sh maps `src/<Project>/...` (and `src/<Group>/<Project>/...`) files to their DLL through the nearest .csproj, so patches under src/ (0027, Jellyfin.Drawing.Skia) are no longer refused.

Checks on v12.4 + 0001-0029 from a clean worktree: Api.Tests 210/210, Controller.Tests 254/254, MediaEncoding.Tests 109/110 (1 skipped upstream), Server.Implementations.Tests 1097/1109 (12 skipped upstream), Drawing.Skia.Tests 30/30.

Watch item (ada review #15616): patch 0026 makes every Playlist DTO load all its linked children and check each one's visibility, so a list of many big playlists costs N×M. Small here (music lives on Navidrome).

Deployed 2026-11-30 11:58 UTC (USER Yes #15629, ada review agree #15616): image `jellyfin-patched:12.4-p4` (91c56c584c9c), build.sh smoke test passed, all 101 shared assembly versions match the base, 6 DLLs replaced (Emby.Server.Implementations, Jellyfin.Api, Jellyfin.Drawing.Skia, Jellyfin.Server.Implementations, MediaBrowser.Controller, MediaBrowser.MediaEncoding). Two starts (10.7 s, 8.9 s): 0 [ERR], one Intro Skipper (12.0.8.0) loaded; the superseded 12.0.6.0 folder is gone. Three HLS segment requests aborted at 150 ms: no [ERR], ffmpeg stopped. Rollback: `image: jellyfin-patched:12.4-p3` (6e2ab5ec6788) in ~/media/docker-compose.yml (backup .bak-p3-task208), same `up -d --no-deps jellyfin`; p4 has no DB change.

### Build (tooling, not in the image)
- `build/build-full.sh`: builds a from-source image (whole Jellyfin.Server, self-contained, runtime pinned to the base image's) from a series branch, for upstream changes that patch overlays cannot carry (DB migrations). Gates: runtime, Jellyfin assembly versions, no base file missing; then the smoke test. Default tag `<VERSION>-full-test`; never deploys. Task 208 measured p4 + #18072 + #18258 with it (team repo task208/server/fullbuild.md).

Not in p4: #18258 and #18072 change the database; they need the from-source build (task 208 part server-fullbuild). The `Embedded Image Extractor` cancel errors in the log are a different path, left as is.

## 12.4-p3 — 2026-11-22 (task 189)

Five upstream fixes, picked in task 189 (team repo task189/server.md, USER Yes #13630). Patches 0001-0015 unchanged (regenerated byte-identical).

### Fixed
- HLS remux with transcoded audio (our DTS/TrueHD → eac3 path, patch 0010) now keeps the audio from the keyframe the copied video starts on, so there is no audio gap after a seek or resume (patch 0016, upstream #18578 f959bed34f). Tests: HlsPrerollTests 12 (4 fail without it).
- Subtitle cache freshness is keyed by source path + ffmpeg stream index + size/mtime ("v2" meta), so a replaced file or reordered streams no longer serve stale subtitles (patch 0017, upstream #18577 805600b46a). Old v1 caches re-extract once on first use. Tests: SubtitleCacheMetadataTests (they don't compile against the old code).
- `/Items/Suggestions` without `userId` is scoped to the calling user instead of running with no user, so library access and parental limits apply (patch 0018, upstream #18568 bdcc33b60c). Tests: SuggestionsControllerTests 6, ours (2 fail without it).
- Batch item saves bind their lookups as one parameter, so a big save stays under SQLite's variable limit (patch 0019, upstream #18645 063b5d0001). Preventive, no hits in our logs. Tests: ItemPersistenceOwnedRowTests (2 fail without it).
- Logout no longer writes the device's access token to the log, and QuickConnect expiry no longer logs secrets (patch 0020, Emby.Server.Implementations part of upstream #18305 ed76cb36e5; the Schedules Direct hunk is left out because Live TV is unused and build.sh cannot map src/). 7 token lines were in our logs 11-11..11-21. Tests: NoSecretsInLogsTests 2, ours (both fail without it).

Checks on v12.4 + 0001-0020 from a clean worktree: `dotnet build Jellyfin.Server -c Release` with analyzers, 0 warnings, 0 errors. Api.Tests 197/197, Controller.Tests 254/254, MediaEncoding.Tests 109/110 (1 skipped upstream), Server.Implementations.Tests 1092/1104 (12 skipped upstream). Every file in 0016-0020 maps to a DLL the base image ships.

Deployed 2026-11-22 11:17 UTC (USER Yes #13647, ada review agree #13642's chain): image `jellyfin-patched:12.4-p3` (manifest 6e2ab5ec6788), build.sh smoke test passed, startup complete in 9.5 s with no errors, all 5 swapped DLLs differ from p2. Rollback: `image: jellyfin-patched:12.4-p2` (4ba6021dc23d) in ~/media/docker-compose.yml, same `up -d --no-deps jellyfin`. No tag, no GHCR push.

Not in p3: upstream #18409 (HLS segments not blocked behind a job restart) waits for a live seek test on a DTS remux. It is on series branch `patched/12.4-p3-hls` with a null-guard for patch 0012 that its tests need.

## 12.4-p2 — unreleased (task 176)

### Added
- Wake a sleeping library disk when a video's item is fetched (patch 0015, task 176, USER #12984): GET /Items/{id} (and the legacy /Users/{userId}/Items/{id}) for a playable video backed by one local file reads 64 KiB at its start, middle and end in the background, so a NAS disk asleep after an hour without reads spins up while the viewer is still on the details page instead of after Play (2640 starts 11-04..11-17: 9.1 s / 13.3 s first byte per volume, 15 of 81 after >60 min idle, 0 of 306 after 5-30 min). Never delays or fails the request; once per file per 5 min; at most 2 at once (more skipped); per-file memory capped at 4096. Log `Prewarm <id> <ms> ms, <bytes> bytes, trigger item` at Information (ada review: the live check needs the line). Tests: MediaPrewarmTests (16), UserLibraryControllerPrewarmTests (2, fail without the hook; one non-parallel collection, ada review); Jellyfin.Api.Tests 191/191 with analyzers.

## Watcher — 2026-11-13

### Added
- Bloodhound watches Jellyfin for Kodi too (`check_kodi_addon`, task 151): new upstream jellyfin-kodi releases, and new master commits since the last run, flagging every commit that touches a file our public copy (sinful1992/jellyfin-kodi `dev`) changed. The base is the merge-base of upstream master and our branch, read each run, so it follows our merges. Translation-only days post nothing; their count is added to the next post. Report only; merging stays manual. Mirror: `~/.local/state/jellyfin-watch/jellyfin-kodi.git` (bare, blob-less, made on first run). Commits are read along the first-parent line, and a PR merge counts by its whole change set (`git diff sha^1 sha`), so each upstream PR is one line and a merged Weblate PR stays quiet (ada's review). Releases are read before any state moves, so a rate-limited API call leaves the run for the next day. Tests: `python3 -m unittest discover -s watch/tests` (14).

## 12.4-p1 — 2026-10-29

Base `v12.4` · image `jellyfin-patched:12.4-p1`
Built on `lscr.io/linuxserver/jellyfin:12.4ubu2604-ls57@sha256:3894d9eae88418d3cf9ac6349392d2c4dad818365a59565d19edc38098897044`

### Changed
- Move the series to upstream v12.4: .NET runtime 10.0.13 → 10.0.14 (security release: CVE-2026-111497 and CVE-2026-114148 are new; CVE-2026-70197 and CVE-2026-102870 were already listed for 10.0.13 and are listed again) and the Microsoft packages 10.0.12 → 10.0.14 (#18535); no code fix, no DB migration. jellyfin-web 12.4 only moves @jellyfin/sdk to 1.0.2
- All 14 series commits rebased cleanly; patches/ regenerated byte-identical

<details><summary>Contains 14 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Only label Dolby Vision in HLS for clients that declared DOVI support
- Prefer eac3/ac3 over aac when transcoding multichannel audio
- Default resized images to quality 80 and pre-render the shapes clients ask for
- Binge-ahead: serve a prepared H.264 copy of the next episodes to devices that can't play them
- Binge-ahead: ignore device records with no user
- Log where a video stream request spends its time before the first byte

</details>

## 12.3-p1 — 2026-10-23

Base `v12.3` · image `jellyfin-patched:12.3-p1`
Built on `lscr.io/linuxserver/jellyfin:12.3ubu2604-ls56@sha256:4212ca390fbc6bd5002048d2d2ce2b8a5b1ad278ec4cbabe6519869117404308`

### Changed
- Move the series to upstream v12.3 (7 upstream fixes since v12.2: #18243 probe crash without frame size, #18309 subtitle charset crash, #18343 TMDb year-off-by-one tie, #18267 non-finite ratings, #18325 HalfTopAndBottom filter, #18337 warnings, #18418 Microsoft package bump; no DB migration)
- All 14 series commits rebased cleanly; patches/ regenerated byte-identical

<details><summary>Contains 14 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Only label Dolby Vision in HLS for clients that declared DOVI support
- Prefer eac3/ac3 over aac when transcoding multichannel audio
- Default resized images to quality 80 and pre-render the shapes clients ask for
- Binge-ahead: serve a prepared H.264 copy of the next episodes to devices that can't play them
- Binge-ahead: ignore device records with no user
- Log where a video stream request spends its time before the first byte

</details>

## 12.2-p1 — 2026-10-11

Base `v12.2` · image `jellyfin-patched:12.2-p1`
Built on `lscr.io/linuxserver/jellyfin:12.2ubu2604-ls53@sha256:1bb4f88d822a0510bb3604b68aacb80d77c1d2a30181e500090c65111b98723b`

### Added
- Log where a video stream request spends its time before the first byte

### Changed
- Move the series to upstream v12.2 (84 upstream commits since v12.1, incl. a DB migration: `MakeOwnerIdIndexesPartial`)
- Drop 28 release-12.z backports that v12.2 now ships
- Fix SA1210 using order in ApplicationHost and DtoService

<details><summary>Contains 14 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Only label Dolby Vision in HLS for clients that declared DOVI support
- Prefer eac3/ac3 over aac when transcoding multichannel audio
- Default resized images to quality 80 and pre-render the shapes clients ask for
- Binge-ahead: serve a prepared H.264 copy of the next episodes to devices that can't play them
- Binge-ahead: ignore device records with no user
- Log where a video stream request spends its time before the first byte

</details>

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll, Jellyfin.Server.Implementations.dll, MediaBrowser.Controller.dll

## 12.1-p8 — 2026-10-03

Base `v12.1` · image `jellyfin-patched:12.1-p8`
Built on `lscr.io/linuxserver/jellyfin:12.1ubu2604-ls51@sha256:b0b6d034aa52ed6e1a76daaa3d7ed29039d2b802a50fa8ffd1d9fc8d3fd836c7`

**Binge-ahead: ignore device records with no user.** A record saved from a PlaybackInfo made with an API key has an
empty user id, and the nightly task threw in `GetUserById` and prepared nothing (the first real run, 2026-10-03
04:00, failed this way). Such records are no longer stored, and ones already on disk are skipped.

### Added
- Binge-ahead: ignore device records with no user

<details><summary>Contains 41 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Use Samples extra rule for Sample folders and expand tests
- Reconcile missing episodes by episode, not by number
- Decode HTML entities in OMDb responses
- Fix playlist views
- Only regenerate extra names that were generated by the scan
- Add tests for extra names set by local metadata
- Skip optimistic expressions when parsing series names
- Add regression tests for series names from release folders
- Trim release tests into existing suites and cover NNNNxNNNN
- Read the image region when determining TMDb image language in `TmdbUtils`
- Fix typo when parsing codec_tag_string
- Serve graphical subtitles as raw files with range support
- Set provider id in TmdbEpisodeProvider
- Only label Dolby Vision in HLS for clients that declared DOVI support
- Prefer eac3/ac3 over aac when transcoding multichannel audio
- Match artist creation lookups using CleanName
- Fix test concurrency
- Fix formatting issue in PlayCommandQueueTests
- Retry MusicBrainz requests when the server is busy
- Log chapter image extraction once per video
- Fix the item type name of BaseItemKind.Channel
- Don't apply the allowed tags filter to by-name items
- Add by-name visibility tests for users with allowed tags
- update tw.json
- Scope the music library cover image to that library's artists
- Check media dir write permission
- Adding file creation check
- Apply stereo downmix filter consistently to progressive audio transcodes
- Use MusicBrainz artist name first
- Responding to feedback, switching to FileHelper
- Default resized images to quality 80 and pre-render the shapes clients ask for
- Binge-ahead: serve a prepared H.264 copy of the next episodes to devices that can't play them
- Binge-ahead: ignore device records with no user

</details>

### Tooling
- hooks: read the changelog with a here-string so a long file can't SIGPIPE the check
- Binge-ahead: ignore device records with no user (12.1-p8)

Assemblies replaced: Emby.Naming.dll, Emby.Server.Implementations.dll, Jellyfin.Api.dll, Jellyfin.Server.Implementations.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll, MediaBrowser.Providers.dll

## 12.1-p7 — 2026-10-03

Base `v12.1` · image `jellyfin-patched:12.1-p7`
Built on `lscr.io/linuxserver/jellyfin:12.1ubu2604-ls51@sha256:b0b6d034aa52ed6e1a76daaa3d7ed29039d2b802a50fa8ffd1d9fc8d3fd836c7`

**Images: quality 80 by default, and the sizes clients ask for are pre-rendered.** A resize request with no
`quality` used to encode at 100 (a 300 px poster ~113 KB vs ~28 KB at 80). Requests without a resize still get the
original file. The served resize shapes are counted (`data/image-shapes.json`), and the daily 03:30 "Pre-render
images" task renders the most-requested ones for items added in the last 7 days, so the first view is a cache hit.

**Binge-ahead (team task 8, S1).** For a device that has to transcode an episode for video reasons only (the Fire TV
on HEVC Main 10), the daily 04:00 "Binge-ahead" task prepares an H.264 copy of the next 2 unplayed episodes of that
series (`cache/prepared/`, at most 4, deleted once played or after 14 days). That client's PlaybackInfo for the
episode then answers direct play of the prepared file under the original source id, and its stream request is
served from it. New replaced assemblies: `MediaBrowser.Controller`, `Emby.Server.Implementations`, `Jellyfin.Api`.

### Added
- Default resized images to quality 80 and pre-render the shapes clients ask for
- Binge-ahead: serve a prepared H.264 copy of the next episodes to devices that can't play them

<details><summary>Contains 40 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Use Samples extra rule for Sample folders and expand tests
- Reconcile missing episodes by episode, not by number
- Decode HTML entities in OMDb responses
- Fix playlist views
- Only regenerate extra names that were generated by the scan
- Add tests for extra names set by local metadata
- Skip optimistic expressions when parsing series names
- Add regression tests for series names from release folders
- Trim release tests into existing suites and cover NNNNxNNNN
- Read the image region when determining TMDb image language in `TmdbUtils`
- Fix typo when parsing codec_tag_string
- Serve graphical subtitles as raw files with range support
- Set provider id in TmdbEpisodeProvider
- Only label Dolby Vision in HLS for clients that declared DOVI support
- Prefer eac3/ac3 over aac when transcoding multichannel audio
- Match artist creation lookups using CleanName
- Fix test concurrency
- Fix formatting issue in PlayCommandQueueTests
- Retry MusicBrainz requests when the server is busy
- Log chapter image extraction once per video
- Fix the item type name of BaseItemKind.Channel
- Don't apply the allowed tags filter to by-name items
- Add by-name visibility tests for users with allowed tags
- update tw.json
- Scope the music library cover image to that library's artists
- Check media dir write permission
- Adding file creation check
- Apply stereo downmix filter consistently to progressive audio transcodes
- Use MusicBrainz artist name first
- Responding to feedback, switching to FileHelper
- Default resized images to quality 80 and pre-render the shapes clients ask for
- Binge-ahead: serve a prepared H.264 copy of the next episodes to devices that can't play them

</details>

### Tooling
- Default image quality, learned pre-render, and binge-ahead (12.1-p7)
- Merge the hand-written 12.1-p6 changelog entry into the generated one

Assemblies replaced: Emby.Naming.dll, Emby.Server.Implementations.dll, Jellyfin.Api.dll, Jellyfin.Server.Implementations.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll, MediaBrowser.Providers.dll

## 12.1-p6 — 2026-10-02

Base `v12.1` · image `jellyfin-patched:12.1-p6`
Built on `lscr.io/linuxserver/jellyfin:12.1ubu2604-ls51@sha256:b0b6d034aa52ed6e1a76daaa3d7ed29039d2b802a50fa8ffd1d9fc8d3fd836c7`

Base image moved to LinuxServer `12.1ubu2604-ls51` (jellyfin-ffmpeg8 8.1.3-1, libsqlite3-0 security update),
plus 15 `release-12.z` backports p5 did not carry (cherry-picked `-x`, so port-check drops them at 12.1.1).
USER chose this scope (team task 5, #174/#191). 13 more were left out: 9 touch Jellyfin.Server or the
Jellyfin.Database projects, which this build cannot ship (6 of them are migrations already applied here), and
4 rating-table commits depend on one of those. All 13 arrive with 12.1.1. Triage: team repo `jellyfin/server/upstream.md`.

### Added
- Match artist creation lookups using CleanName (upstream `e647b23e9`)
- Fix test concurrency (upstream `edab01622`)
- Fix formatting issue in PlayCommandQueueTests (upstream `19d14a8c1`)
- Retry MusicBrainz requests when the server is busy (upstream `887d3cee9`)
- Log chapter image extraction once per video (upstream `f2ee0ca08`)
- Fix the item type name of BaseItemKind.Channel (upstream `9ef2be77e`)
- Don't apply the allowed tags filter to by-name items (upstream `53f08961c`)
- Add by-name visibility tests for users with allowed tags (upstream `15fba9d3f`)
- update tw.json (upstream `529a54ebd`)
- Scope the music library cover image to that library's artists (upstream `48ce24861`)
- Check media dir write permission (upstream `ea0a7527b`)
- Adding file creation check (upstream `7ffdf7ca1`)
- Apply stereo downmix filter consistently to progressive audio transcodes (upstream `ba256d15d`)
- Use MusicBrainz artist name first (upstream `c64cfa5a0`)
- Responding to feedback, switching to FileHelper (upstream `afadb086c`)

<details><summary>Contains 38 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Use Samples extra rule for Sample folders and expand tests
- Reconcile missing episodes by episode, not by number
- Decode HTML entities in OMDb responses
- Fix playlist views
- Only regenerate extra names that were generated by the scan
- Add tests for extra names set by local metadata
- Skip optimistic expressions when parsing series names
- Add regression tests for series names from release folders
- Trim release tests into existing suites and cover NNNNxNNNN
- Read the image region when determining TMDb image language in `TmdbUtils`
- Fix typo when parsing codec_tag_string
- Serve graphical subtitles as raw files with range support
- Set provider id in TmdbEpisodeProvider
- Only label Dolby Vision in HLS for clients that declared DOVI support
- Prefer eac3/ac3 over aac when transcoding multichannel audio
- Match artist creation lookups using CleanName
- Fix test concurrency
- Fix formatting issue in PlayCommandQueueTests
- Retry MusicBrainz requests when the server is busy
- Log chapter image extraction once per video
- Fix the item type name of BaseItemKind.Channel
- Don't apply the allowed tags filter to by-name items
- Add by-name visibility tests for users with allowed tags
- update tw.json
- Scope the music library cover image to that library's artists
- Check media dir write permission
- Adding file creation check
- Apply stereo downmix filter consistently to progressive audio transcodes
- Use MusicBrainz artist name first
- Responding to feedback, switching to FileHelper

</details>

### Tooling
- Drop the 13 backports this build cannot ship from 12.1-p6
- Take the remaining release-12.z backports and the ls51 base (12.1-p6)
- watch: port-check release-12.z between tags; log every run
- Deploy 12.1-p5 to the live server
- Merge the hand-written 12.1-p5 changelog entry into the generated one

Assemblies replaced: Emby.Naming.dll, Emby.Server.Implementations.dll, Jellyfin.Api.dll, Jellyfin.Server.Implementations.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll, MediaBrowser.Providers.dll

## 12.1-p5 — 2026-10-01

Base `v12.1` · image `jellyfin-patched:12.1-p5`
Built on `lscr.io/linuxserver/jellyfin:12.1ubu2604-ls50@sha256:51252e7a416e703cdc3cd91e8a54673a2430cc80409be8a38abe511411577b95`

**DEPLOYED 2026-10-01 11:54** (idle-gated). Live: healthy, 0 ERR/FTL, Intro Skipper loaded. Verified on the Living Room TV with Minions (remembered TrueHD 7.1): ffmpeg `-codec:v:0 copy`, audio `ac3 -ac 6 -ab 640000`; ExoPlayer `audioTrackInit enc=ac3, 5.1` (bitstreamed, no decoder); video layer `BT2020_ITU_PQ`, HDR metadata present. Rollback = `image: jellyfin-patched:12.1-p4` (compose backup `docker-compose.yml.bak-20261001-p4`), no migrations.

**Fix: surround sound lost when audio is transcoded for the Living Room TV.** Multichannel sources (TrueHD 7.1 on
17 films with a remembered TrueHD track) were converted to AAC 5.1, which the TV app decodes to PCM and the TV
outputs as stereo. For 6+ channel input Jellyfin now prefers E-AC3/AC3 when the client lists them. In practice the
result is **AC3 5.1 at 640 kbps**: `eac3` is not in Jellyfin's `_requiredEncoders` list, so `CanEncodeToAudioCodec("eac3")`
is false and AC3 is the first usable codec. The TV bitstreams it to the soundbar. New replaced assembly:
`MediaBrowser.Controller` (private method only, no API change).

### Added
- Prefer eac3/ac3 over aac when transcoding multichannel audio

<details><summary>Contains 23 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Use Samples extra rule for Sample folders and expand tests
- Reconcile missing episodes by episode, not by number
- Decode HTML entities in OMDb responses
- Fix playlist views
- Only regenerate extra names that were generated by the scan
- Add tests for extra names set by local metadata
- Skip optimistic expressions when parsing series names
- Add regression tests for series names from release folders
- Trim release tests into existing suites and cover NNNNxNNNN
- Read the image region when determining TMDb image language in `TmdbUtils`
- Fix typo when parsing codec_tag_string
- Serve graphical subtitles as raw files with range support
- Set provider id in TmdbEpisodeProvider
- Only label Dolby Vision in HLS for clients that declared DOVI support
- Prefer eac3/ac3 over aac when transcoding multichannel audio

</details>

### Tooling
- Prefer eac3/ac3 over aac when transcoding multichannel audio (12.1-p5)
- Deploy 12.1-p4 to the live server
- Merge the hand-written 12.1-p4 changelog entry into the generated one

Assemblies replaced: Emby.Naming.dll, Emby.Server.Implementations.dll, Jellyfin.Api.dll, Jellyfin.Server.Implementations.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll, MediaBrowser.Providers.dll

## 12.1-p4 — 2026-10-01

Base `v12.1` · image `jellyfin-patched:12.1-p4`
Built on `lscr.io/linuxserver/jellyfin:12.1ubu2604-ls50@sha256:51252e7a416e703cdc3cd91e8a54673a2430cc80409be8a38abe511411577b95`

**DEPLOYED 2026-10-01 10:59** (idle-gated). Live: healthy in 2 s, 0 ERR/FTL, Intro Skipper 12.0.4.0 loaded. Verified on the Living Room TV: Minions (DV P8.1 + remembered TrueHD) → ExoPlayer `[X]` hvc1 variant, ffmpeg `-codec:v:0 copy`, `IsVideoDirect=True`, BT2020/PQ 10-bit at the TV, ffmpeg ~2% CPU once throttled (was 1h19m pinned). DOVI-declaring request still gets `SUPPLEMENTAL-CODECS="dvh1.08.06/db1p"`. Rollback = `image: jellyfin-patched:12.1-p3` (compose backup `docker-compose.yml.bak-20261001-p3`), no migrations.

**Fix: 4K Dolby Vision titles fully re-encoded on the Living Room TV when only the audio needed converting.**
A DV profile 8 stream copied into HLS was labelled `SUPPLEMENTAL-CODECS="dvh1…"` for every client. The TV app
(hero.31, ExoPlayer) treats that variant as Dolby Vision and takes the same-bandwidth H.264 SDR fallback instead,
so a TrueHD→AAC audio transcode became a full 4K software HEVC decode (Minions 2026-09-30: CPU pinned for 1h19m, 1.06x).
Now the DV label is only emitted when the client's request declares a DOVI range type — the rule upstream already
applies to the profile 5 variant. Video is still copied untouched. New replaced assembly: `Jellyfin.Api`.

### Added
- Only label Dolby Vision in HLS for clients that declared DOVI support

<details><summary>Contains 22 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Use Samples extra rule for Sample folders and expand tests
- Reconcile missing episodes by episode, not by number
- Decode HTML entities in OMDb responses
- Fix playlist views
- Only regenerate extra names that were generated by the scan
- Add tests for extra names set by local metadata
- Skip optimistic expressions when parsing series names
- Add regression tests for series names from release folders
- Trim release tests into existing suites and cover NNNNxNNNN
- Read the image region when determining TMDb image language in `TmdbUtils`
- Fix typo when parsing codec_tag_string
- Serve graphical subtitles as raw files with range support
- Set provider id in TmdbEpisodeProvider
- Only label Dolby Vision in HLS for clients that declared DOVI support

</details>

### Tooling
- Only label Dolby Vision in HLS for clients that declared DOVI support (12.1-p4)
- Deploy 12.1-p3 to the live server

Assemblies replaced: Emby.Naming.dll, Emby.Server.Implementations.dll, Jellyfin.Api.dll, Jellyfin.Server.Implementations.dll, MediaBrowser.MediaEncoding.dll, MediaBrowser.Providers.dll

## 12.1-p3 — 2026-09-29

Base `v12.1` · image `jellyfin-patched:12.1-p3`
Built on `lscr.io/linuxserver/jellyfin:12.1ubu2604-ls50@sha256:51252e7a416e703cdc3cd91e8a54673a2430cc80409be8a38abe511411577b95`

**DEPLOYED 2026-09-29 15:38** (idle-gated; waited out a Living Room TV session). Live: healthy in 12 s, 0 ERR/FTL, Intro Skipper 12.0.4.0 loaded, library scan completed, stream 401 unauth / 206 authed. Unit tests: Naming 701, Providers 501, MediaEncoding 100, Api subtitle+auth 15, Server.Implementations 946 — all pass. Rollback = `image: jellyfin-patched:12.1-p2`, no migrations.

**Upstream backports, not our own work:** 13 commits cherry-picked with `-x` from `release-12.z`
after v12.1, so `port-check` DROPs them at the 12.1.1 bump. Taken: #17964 Sample folders as extras,
#18090 missing episodes reconciled by episode identity, #18096 OMDb HTML entities, #18104 playlist
views, #18139 NFO extra names kept, #18061 series-name parsing from release folders, #18150 TMDb
image language by region, #18164 `codec_tag_string` probe typo, #18168 PGS/VobSub served raw with
range support (inside the already-ticketed `Stream.{format}` action — no new routes).
**Skipped, with reasons:** music (#18005 #18192 #18095 #18148 — Jellyfin has no music library,
music is Navidrome), #18195 (progressive transcodes only; every progressive stream here is
`static=true`), #18196 (post-scan ANALYZE for fresh-install skew; would add two DB assemblies),
migrations that already ran (#18059 #18073), ratings (#18057 #18134 — re-runs a ratings migration,
no GB change), #18161 (trickplay off), #18138, #18132, #18107 (chapter images off).
New replaced assemblies: `Emby.Naming`, `MediaBrowser.Providers`, `MediaBrowser.MediaEncoding`.
One public signature removed (`TmdbUtils.AdjustImageLanguage`) — no caller outside Providers.

### Added
- Use Samples extra rule for Sample folders and expand tests (upstream `63998cb0f`)
- Reconcile missing episodes by episode, not by number (upstream `f50ab1997`)
- Decode HTML entities in OMDb responses (upstream `46e8ec550`)
- Fix playlist views (upstream `7d41bd299`)
- Only regenerate extra names that were generated by the scan (upstream `445dcbb48`)
- Add tests for extra names set by local metadata (upstream `d5dc2e1dc`)
- Skip optimistic expressions when parsing series names (upstream `58d2c94eb`)
- Add regression tests for series names from release folders (upstream `83d2b87eb`)
- Trim release tests into existing suites and cover NNNNxNNNN (upstream `f02164771`)
- Read the image region when determining TMDb image language in `TmdbUtils` (upstream `9558dfc3b`)
- Fix typo when parsing codec_tag_string (upstream `e4c0ccb32`)
- Serve graphical subtitles as raw files with range support (upstream `5bc55af02`)
- Set provider id in TmdbEpisodeProvider (upstream `c2284022e`)

<details><summary>Contains 21 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them
- Use Samples extra rule for Sample folders and expand tests
- Reconcile missing episodes by episode, not by number
- Decode HTML entities in OMDb responses
- Fix playlist views
- Only regenerate extra names that were generated by the scan
- Add tests for extra names set by local metadata
- Skip optimistic expressions when parsing series names
- Add regression tests for series names from release folders
- Trim release tests into existing suites and cover NNNNxNNNN
- Read the image region when determining TMDb image language in `TmdbUtils`
- Fix typo when parsing codec_tag_string
- Serve graphical subtitles as raw files with range support
- Set provider id in TmdbEpisodeProvider

</details>

### Tooling
- Backport 13 upstream release-12.z fixes into the series (12.1-p3)
- watch: fix NameError in the base-tag-unlisted branch (rels was out of scope)
- watch: split Discord posts at 1900 chars; dump content if a post fails
- access-report: read repeated fields= params (Kotlin SDK form)
- Deploy 12.1-p2 to the live server

Assemblies replaced: Emby.Naming.dll, Emby.Server.Implementations.dll, Jellyfin.Api.dll, Jellyfin.Server.Implementations.dll, MediaBrowser.MediaEncoding.dll, MediaBrowser.Providers.dll

## 12.1-p2 — 2026-09-20

Base `v12.1` · image `jellyfin-patched:12.1-p2`
Built on `lscr.io/linuxserver/jellyfin:12.1ubu2604-ls50@sha256:51252e7a416e703cdc3cd91e8a54673a2430cc80409be8a38abe511411577b95`

**DEPLOYED 2026-09-20 01:36** (idle-gated; an earlier cut went live at 01:08 over an active session — see the ticket defect below). Live: 0 errors, 401 ×3, persistent tickets writing, `h264_vaapi`, Suits list 590 → 160 ms, movie grid 330 → 160 ms. Rollback = `image: jellyfin-patched:12.1-p1`, no migrations.

**First performance commits in the series, chosen from measuring this server rather than
upstream's tracker.** EF command logging on a 134-episode series list with the Android TV
app's field set: **~1,480 database commands for one request, ~1 s, of which the database itself
took under 100 ms** — the cost is round-trips. Per item: media streams, attachments, two
alternate-version link lookups, the media-segment flag (all inside `item.GetMediaSources()`),
a trickplay query per media source, and a chapters query. Three new commits:

- **Batch the reads GetMediaSources repeats per item across a page of DTOs** — `PagePrefetch`, a
  request-scoped (`AsyncLocal`) batch opened by `DtoService` for a page; `MediaSourceManager`,
  `LibraryManager` and `MediaSegmentManager` answer whole-item reads from it while open. Nothing
  cached across requests.
- **Fetch a page's trickplay manifests with one query instead of one per media source.**
- **Fetch a page's chapters with one query instead of one per item.**

**Verified** on a copy of the live config: DTOs byte-identical to `12.1-p1` across 8 request
shapes (series list, season, movie grid, NextUp, audio, single item, streams-only, trickplay-only);
1,481 → 12 database commands and 910 → 235 ms on the full-series list; movie grid 560 → 240 ms.
**Stated limit:** this library has no alternate-version links (all 95 `LinkedChildren` rows are
collection links), so the batched alternate-version path returned empty on every compared request
— it is exercised for correctness only when two versions of a film are merged.

**Also fixed — a defect in our own auth patch, found by the deploy of this very image:**
stream tickets lived in memory, so **every server restart revoked them** and any client that
fetches its direct-play stream uncredentialed (the Android TV app) fell into a loop of 401s
until the user pressed play again. Seen live 2026-09-20 01:08, bedroom TV, two minutes dark.
True of every fork image since `10.11.11-p1`; never noticed because restarts happened at night.
`StreamTicketStore` now persists to `data/stream-tickets.json` (written on issue, refreshed at
most once a minute while a stream slides a ticket, reloaded at startup minus expired entries);
4 new unit tests. Series is now **8 commits**.

**Replaced assembly set grows 2 → 3:** `Jellyfin.Server.Implementations.dll` joins
`Emby.Server.Implementations.dll` and `Jellyfin.Api.dll`. `MediaBrowser.Controller` — the
assembly plugins bind against — is deliberately untouched: batch loaders sit on the concrete
classes, reached by type test.

<details><summary>Contains 8 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Batch the reads GetMediaSources repeats per item across a page of DTOs
- Fetch a page's trickplay manifests with one query instead of one per media source
- Fetch a page's chapters with one query instead of one per item
- Persist stream tickets so a server restart does not revoke them

</details>

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll, Jellyfin.Server.Implementations.dll

## 12.1-p1 — 2026-09-19

Base `v12.1` · image `jellyfin-patched:12.1-p1`
Built on `lscr.io/linuxserver/jellyfin:12.1ubu2604-ls50@sha256:51252e7a416e703cdc3cd91e8a54673a2430cc80409be8a38abe511411577b95`

**DEPLOYED 2026-09-19 23:29.** Live server migrated 12.0 → 12.1 (3 code migrations,
`StripEmbeddedLinkedChildren` cleaned 2768 items), startup 15 s, 0 `[ERR]`/`[FTL]`, `vaapi`
intact, Intro Skipper 12.0.4.0 loaded unchanged, auth patch 401 ×3 live, PlaybackInfo → 206.
Pre-migration backup: `/mnt/data/docker-data/_jellyfin-pre-12.1-backup-20260919-232810`
(full config minus `cache/` + `transcodes/`; 4.5G). `jellyfin-patched:12.0-p1` kept on disk.
That snapshot predates `logging.json` (2026-09-20) — a rollback drops the access log; re-copy
`config/logging.json` in after restoring.

**Base bump: 12.0 → 12.1.** Upstream tagged `v12.1` on 2026-09-15 (47 PRs / 148 files)
and LinuxServer published `12.1ubu2604-ls50` the same day. The 12.0→12.1 diff touches
**none** of the 12 files the series changes; `patched/12.1` is `patched/12.0` rebased onto
`v12.1` with no conflicts and byte-identical series content. `patched/12.0` is archived
(tag `v12.0-p1` still rebuilds it).

The series is unchanged: 4 commits (stream-ticket auth). Still needed — at `v12.1`
`GetAudioStream`/`GetVideoStream` carry no `[Authorize]`. `UserDataManager.cs` is
untouched upstream, so the unported userdata fix stays unported.

**12.1 is another one-way DB upgrade**: 4 migration routines
(`ConsolidateLocalizedUserViews`, `RepairAlternateVersionLinks`, `MigrateRatingLevels`,
`StripEmbeddedLinkedChildren`) + 3 EF schema migrations. The pre-12.0 config backup does
not cover a 12.1 rollback; take a fresh stopped-container copy before deploying.

Intro Skipper: `targetAbi` is a minimum, not a pin. The 12.0→12.1 public API only gained
members (`ILibraryManager.GetTagNames`, `ILiveTvManager.IsEnabledForUser`) and no type
the plugin implements changed, so the `12.0/` line (12.0.4.0 installed) is expected to
load unchanged. Verified at deploy, not assumed — the smoke test does not check plugin load.

### Tooling
- Base tag and series are now DERIVED from `VERSION` in `build.sh`, `regen-patches.sh`,
  `release.py`, `port-check.py` and the watcher (the hook already did this). The 12.0
  bump left `release.py` and `port-check.py` on `patched/10.11.11`, and `12.0-p1` was cut
  by hand as a result — no manifest, no GitHub release.
- Watcher: new `check_base_image` watches LinuxServer's release-tag images — the thing
  that actually gates a bump. Both 12.0 and 12.1 images had to be found by hand; 12.1
  sat unbumped 2026-09-15..19 with every gate clear because nothing said so.
- Watcher: the Intro Skipper line is picked at run time (newest line ≤ our base that
  exists), so a base bump to 12.1 keeps watching `12.0/` instead of reporting an empty
  `12.1/` line every day.

Series diff vs the previous manifest (`10.11.11-p5` — `12.0-p1` was cut by hand and has
none): the two "removed" commits went at 12.0, and the two "changed" ones differ only in
patch-id, which is not stable across a base bump.

<details><summary>Contains 4 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication

</details>

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll

## 12.0-p1 — 2026-09-09

Base `v12.0` · image `jellyfin-patched:12.0-p1`
Built on `lscr.io/linuxserver/jellyfin:12.0ubu2604-ls48@sha256:0f42497a69fa0441bfd5f9d6bba8694f2a656ec984e571d0ac04c6dd91250039`

**DEPLOYED 2026-09-09 10:59.** Live server migrated 10.11.11 → 12.0 (34 migrations),
Intro Skipper swapped to 12.0.2.0, 0 errors, `vaapi` intact, auth patch live.
Pre-migration backup: `/mnt/data/docker-data/_jellyfin-pre-12.0-backup-20260909-105748`.
**Rollback is no longer a compose edit alone** — the database schema moved.

**Base bump: 10.11.11 → 12.0, and the series moves with it.** `patched/12.0` is now the
source of truth; `patched/10.11.11` is archived and still rebuildable from tag
`v10.11.11-p5`. Upstream cut `v12.0` on 2026-09-08 and LinuxServer published a
release-tag image the same day, which removed the last two blockers.

The series is **4 commits, down from 6**:

- **Dropped** `Backport: fix PGS subtitles for BDMV with TrueHD` — upstream `7c463f5fb`
  is in `v12.0`, so the base now carries it.
- **Not ported** `Read user data from the cache and database, never the item snapshot`.
  Upstream restructured the code it targets; the patch has no target at 12.0.
  **This image therefore lacks a fix that was live in 10.11.11-p5.** Whether the
  favourites-revert defect still occurs at 12.0 is UNANSWERED — it needs a
  reproduction on a running 12.0. Do not re-derive the fix blind.

The rebase itself needed **no manual conflict resolution**: `rerere` replayed the banked
MediaInfoHelper resolution, and dropping the BDMV commit took the SubtitleEncoder
conflict with it.

<details><summary>Contains 4 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication

</details>

### Verified
- `dotnet build Jellyfin.Server -c Release` on **.NET 10** — 0 warnings, 0 errors
- `Jellyfin.Api.Tests` — **145 passed, 0 failed**, including `StreamAccessHandlerTests`
- version gate: base ships `Jellyfin.Api` at `26.4.0.0`, matched
- smoke test: video / audio / HLS unauthenticated endpoints all **401**

**Scope of that smoke test:** it starts a throwaway container, drives the startup wizard
and checks the three unauthenticated media endpoints. It does **not** cover database
migration, transcoding, subtitle extraction or playback. The functional test recorded in
`notes/12.0-port.md` covered those, but against **rc7 on the nightly base** — a different
pairing from what is built here. Re-run it against this image before deploying.

### Tooling
- Watcher rebaselined to 12.0: `PINNED`, `SERIES`, and `release-10.11.z` → `release-12.z`
- Watcher no longer port-checks **backwards** against a base already contained in the
  pinned tag, and skips a target tag that does not resolve
- Documented that the watcher does **not** watch base images — the LinuxServer 12.0
  release tag that unblocked this bump had to be found by hand

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll

## 10.11.11-p5 — 2026-09-07

Base `v10.11.11` · image `jellyfin-patched:10.11.11-p5`
Built on `lscr.io/linuxserver/jellyfin:10.11.11ubu2604-ls47@sha256:438e44330078e6b1a810fdec9dc0f4773e6595edb137c5eb4417a516da4c7f0e`

No change to the patch series; rebuilt for tooling or base reasons.

<details><summary>Contains 6 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Read user data from the cache and database, never the item snapshot
- Backport: fix PGS subtitles for BDMV with TrueHD

</details>

### Tooling
- Functionally test 12.0 on a copy of the live config
- 12.0 on the nightly base: tested, and it works

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll

## 10.11.11-p4 — 2026-09-06

Base `v10.11.11` · image `jellyfin-patched:10.11.11-p4`
Built on `lscr.io/linuxserver/jellyfin:10.11.11ubu2604-ls43@sha256:b8dcc7b71d0ea872b74314da4b995c0cf282b1778438c295996e7be88c70fdda`

No change to the patch series; rebuilt for tooling or base reasons.

<details><summary>Contains 6 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Read user data from the cache and database, never the item snapshot
- Backport: fix PGS subtitles for BDMV with TrueHD

</details>

### Tooling
- Record the 12.0 port: 5 of 6 commits, compiling and tested
- Accept the GHCR image name as a deployed release
- Publish the image from Actions instead of by hand

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll

## 10.11.11-p3 — 2026-09-06

Base `v10.11.11` · image `jellyfin-patched:10.11.11-p3`
Built on `lscr.io/linuxserver/jellyfin:10.11.11ubu2604-ls43@sha256:b8dcc7b71d0ea872b74314da4b995c0cf282b1778438c295996e7be88c70fdda`

No change to the patch series; rebuilt for tooling or base reasons.

<details><summary>Contains 6 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Read user data from the cache and database, never the item snapshot
- Backport: fix PGS subtitles for BDMV with TrueHD

</details>

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll

## 10.11.11-p2 — 2026-09-06

Base `v10.11.11` · image `jellyfin-patched:10.11.11-p2`
Built on `lscr.io/linuxserver/jellyfin:10.11.11ubu2604-ls43@sha256:b8dcc7b71d0ea872b74314da4b995c0cf282b1778438c295996e7be88c70fdda`

No change to the patch series; rebuilt for tooling or base reasons.

<details><summary>Contains 6 change(s)</summary>

- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Read user data from the cache and database, never the item snapshot
- Backport: fix PGS subtitles for BDMV with TrueHD

</details>

### Tooling
- Report GHCR package visibility instead of pretending to set it
- Accept a PAT for the GHCR push, not just the gh token
- Publish the image to GHCR as part of a release
- Ignore __pycache__ from the tools directory
- Enforce version bump + changelog before any commit that changes what ships

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll

## 10.11.11-p1 — 2026-09-06

Base `v10.11.11` · image `jellyfin-patched:10.11.11-p1`
Built on `lscr.io/linuxserver/jellyfin:10.11.11ubu2604-ls43@sha256:b8dcc7b71d0ea872b74314da4b995c0cf282b1778438c295996e7be88c70fdda`

First recorded release. Contains 6 change(s):
- Add a stream-ticket authorization policy
- Issue a stream ticket when playback info is requested
- Require a stream ticket on the media endpoints
- Add regression tests for media endpoint authentication
- Read user data from the cache and database, never the item snapshot
- Backport: fix PGS subtitles for BDMV with TrueHD

Assemblies replaced: Emby.Server.Implementations.dll, Jellyfin.Api.dll, MediaBrowser.Controller.dll, MediaBrowser.MediaEncoding.dll

