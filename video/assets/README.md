# Assets

Media every video uses. The template owns this folder: `make pull-template` replaces it, so don't edit it in a piece's repo.

## Bumpers

- **`bumpers/devrel-logo-reveal.mp4`** — the DevRel logo reveal, about 4 seconds, from Developer Relations. It plays full frame where a deck's `data-bumper` slide falls. Its audio track is silent, so the music carries on under it.

## Music

Music isn't kept in the repo, because music licences usually don't allow sharing the audio file on its own. Download a music file you're licensed to use and save it here as `assets/music.mp3`. Git ignores that file, so it never gets committed, and `make rough-cut` plays it under the opening and closing (`MUSIC=` on the command line leaves music out).
