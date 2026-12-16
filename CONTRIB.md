# CONTRIB.md: diário das contribuições

Fork `ahofty/ableton-live-mcp` de [wstierhout/ableton-live-mcp](https://github.com/wstierhout/ableton-live-mcp), criado em
2026-12-16 a partir do commit `0fe80c4` (2.0.1 + 1). Este arquivo fica só no branch `contrib`, fora dos PRs.

## Estado em 2026-12-16

**Issues abertas, com o ok do Alexandre:** [#20](https://github.com/wstierhout/ableton-live-mcp/issues/20) (item a), [#21](https://github.com/wstierhout/ableton-live-mcp/issues/21) (b) e [#22](https://github.com/wstierhout/ableton-live-mcp/issues/22) (c). **Nenhum PR ainda:**
esperar a resposta do mantenedor. O código está pronto e testado no Live 12.3.8. O `local/integration` não foi enviado ao fork.

| Item | Branch | Base | Testes sem Live | No Live |
|---|---|---|---|---|
| a) Racks de vários níveis | `feat/nested-chain-path` | PR #19 | 524 passam | ok |
| b) Busca de clips por nome | `feat/find-clips` | `main` | 508 passam | ok |
| c) Volume, mute e solo de chain | `feat/rack-chain-mixer` | item a | 530 passam | ok |
| Os três juntos, só para testar | `local/integration` | — | 540 passam | é o que foi testado |

`ruff` e o `export_tool_catalog.py --check` passam nos quatro.

**Teste no Live:** set `~/tmp-als/teste-racks/`, com o preset `Mors - Melody Vibes` (3 níveis, 67 devices; antes, 12
ao alcance). Leitura e escrita no terceiro nível, `-6 dB` e mute/solo numa chain do terceiro nível, valores
devolvidos. `find_clips` em 4 tracks x 208 cenas: ~30 ms.

## Decisões

- **`chain_path=[chain, device, chain, device, ...]`**, ao lado de `chain_index` + `chain_device_index`, que continuam
  iguais. O servidor exige a capability nova, porque um Remote Script antigo ignoraria o parâmetro e editaria o rack.
- **Alinhado com o PR #19:** ele acrescenta `track_type` aos mesmos comandos; o item a parte do commit dele. Se o
  #19 mudar ou for reescrito, refazer a base.
- **`find_clips` usa texto simples**, sem regex, como o `query` de `get_device_parameters`. A varredura é fatiada, para
  não travar o Live. Devolve `clip_index` (de 0) e `scene_number` (de 1).
- **Contagem de tools:** b e c criam uma tool cada. O projeto anuncia "73 tools" em README, manifests e teste; cada
  branch muda para 74. Com os dois, o número certo é 75. Conflito esperado ao juntar.

## Só anotado, sem implementar

- **`write_automation` no tempo 0 no 12.3.x:** recusa fora do 12.4.16, por uma trava de versão. Falta testar se a
  escrita funcionaria sem ela.
- **`record_section` com AIFF:** grava, mas não recorta, porque a extração só lê WAV, e deixa uma track `Bounce`.
- **`inspect_als`:** conta clips e notas das take lanes como se fossem da track.
- **`record_section` apagando clip do Arrangement:** não abrir issue antes de repetir no Live 12.4. Confirmado de novo
  no 12.3.8: sem `back_to_arranger`, o clip some e a gravação sai muda.

## Como retomar

```bash
cd ~/workspaces/music/ableton-live-mcp
git fetch upstream && gh pr view 19 -R wstierhout/ableton-live-mcp
uv run --extra dev pytest -q && uvx ruff check . && uvx ruff format --check .
uv run mcp-server-ableton-live install --replace      # script do branch atual; reiniciar o Live
uvx mcp-server-ableton-live@2.0.1 install --replace   # volta à 2.0.1; reiniciar o Live
```

O `install` deixa um `.bak` ao lado do script a cada troca.

## Textos das issues (publicados em 2026-12-16)

### Issue A

**Title:** [Feature]: Reach devices in racks nested inside racks

**Use case / problem**

`chain_index` + `chain_device_index` reach one level of chains. Many presets nest racks inside racks, and everything
below the first level is out of reach. With one preset I tested (an Audio Effect Rack holding 12 racks, one of which
holds another), `get_rack_info` reaches 12 of its 67 devices.

**Proposed solution**

An optional `chain_path` on `get_device_parameters`, `set_device_parameter` and `get_rack_info`, alternating chain and
device indices: `chain_path=[0, 8, 0, 0, 0, 0]`. `[c, d]` means the same as `chain_index=c, chain_device_index=d`, and
those two arguments keep working unchanged. `get_rack_info` marks nested racks with `is_rack`, so a client can walk
down level by level. A new capability makes an older bridge fail clearly instead of editing the outer rack.

**Additional context**

This touches the same code as #19, so I built it on top of that PR rather than next to it. It adds no new tools. I have
a working branch with tests, also checked on Live 12.3.8 (macOS) by reading and writing a third-level device. Would you
take a PR for this, and would you prefer to wait for #19 first?

### Issue B

**Title:** [Feature]: Find Session clips by name

**Use case / problem**

In a large set, "where is the clip called X?" takes one `get_track_info` per track, and returns every clip of every
track to find one.

**Proposed solution**

`find_clips(query, limit=200)`: case-insensitive text search over the Session clip names of all regular tracks. Each
match has `track_index`, `track_name`, `clip_index`, `scene_number` (the same row counted from 1, as Live shows it),
`scene_name`, `name`, `is_midi_clip` and `length`. The scan is split over Live ticks with the same time budget as
`get_session_notes`, and reports `partial` if it stops early.

**Additional context**

I have a working branch with tests. On Live 12.3.8 (macOS), 4 tracks x 208 scenes take about 30 ms. I know 2.0
consolidated the toolset: would you rather have this as a new tool, or as an option on an existing one such as
`get_session_snapshot`?

### Issue C

**Title:** [Feature]: Volume, mute and solo of rack chains

**Use case / problem**

Balancing layers inside an Instrument or Audio Effect Rack means setting chain volume, mute and solo. `set_drum_pad`
covers mute and solo for Drum Rack pads, but there is nothing for other racks, and no way to read or set chain volume.

**Proposed solution**

`get_rack_info` reports `mute`, `solo`, `volume` and `volume_display` per chain, and a new `set_rack_chain` sets any of
volume, mute and solo in one call. Volume takes the native 0.0-1.0 value or text such as `'-6 dB'`, with the same
conversion as device parameters. All values are checked before any is applied.

**Additional context**

I have a working branch with tests, checked on Live 12.3.8 (macOS). It is built on the `chain_path` proposal, so that it
also works in nested racks, but it could be reduced to one level. Is a separate tool fine, or should this extend an
existing one?
