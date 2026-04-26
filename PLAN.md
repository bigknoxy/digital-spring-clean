# 🧹 Digital Spring Clean — Plan

> **One command. Dramatic results.** An intelligent cleanup engine that reclaims gigabytes with a beautiful real-time progress report.

---

## 🎯 Project Goal

Build a single-invocation script that performs a deep scan and cleanup of your entire macOS user directory, recovering storage by targeting the most common bloating patterns. Output is a live animated TUI showing space reclamation in real-time, ending with a detailed before/after report.

**Target recovery: 10-50 GB on an average macOS dev machine.**

---

## 📦 Tech Stack

| Layer | Choice | Why |
|-------|--------|-----|
| Runtime | Python 3.12+ | Best macOS filesystem APIs + `psutil` |
| TUI Framework | **Rich** + **click** | Progress bars, tree views, live updates, colored reports |
| Filesystem | `pathlib` + `os.stat` + `du` | Precise size tracking without third-party deps |
| Disk Stats | `psutil` | Free/total disk, volume info |
| Duplicate Detection | **xxhash** + chunk hashing | Fast content comparison without full reads |
| Archive/Compress | `zipfile` + `tarfile` | Pack old files before deletion |
| Config | TOML via `tomli` | Safe, human-readable exclusions |

---

## 🏗 Architecture

```
digital-spring-clean/
├── cmd/
│   └── clean.py            # Main entry point + CLI
│   └── clean.sh            # Wrapper: python cmd/clean.py (portable)
├── core/
│   ├── scanner.py          # Top-level directory scanner (du-style)
│   ├── detectors/
│   │   ├── cache_detector.py      # node_modules, __pycache__, .cache, etc.
│   │   ├── duplicate_detector.py  # Content-hash duplicates
│   │   ├── log_detector.py        # Bloated log files
│   │   ├── download_detector.py   # Old downloads, temp files
│   │   ├── docker_detector.py     # Dangling images, stopped containers
│   │   ├── brew_detector.py       # Old brew formulae, casks
│   │   ├── xcode_detector.py      # Old simulators, derived data
│   │   └── general_detector.py    # Core dumps, crash logs, trash
│   ├── actions/
│   │   ├── delete.py           # Safe deletion with undo log
│   │   ├── compress.py         # Archive before delete
│   │   ├── truncate.py         # Truncate large files in-place
│   │   └── archive.py          # Move to archive dir
│   ├── calculator.py       # Size math, projections, summaries
│   └── safety.py           # Whitelist/blacklist, confirmation logic
├── ui/
│   ├── live_display.py     # Rich console live display
│   ├── progress.py         # Animated progress bars per category
│   └── report.py           # Final report generation (Markdown + terminal)
├── config.toml             # Exclusions, thresholds, target dirs
├── undo_log.jsonl          # Every action logged for recovery
└── pyproject.toml
```

---

## 🔍 Cleanup Categories (The "Bloat Index")

### Tier 1: Quick Wins (Zero Risk)
| Target | Typical Savings | Risk |
|--------|----------------|------|
| `node_modules/` (orphaned) | 2-10 GB | Zero — reinstallable |
| `__pycache__/`, `.pyc` | 100-500 MB | Zero |
| Docker dangling images | 5-20 GB | Zero |
| Docker stopped containers | 1-5 GB | Zero |
| `.npm`, `.yarn`, `.pnpm` global caches (old) | 1-5 GB | Zero |
| macOS `~/Library/Caches` | ~500 MB-2 GB | Low |
| Trash / `~/.Trash` | 1-10 GB | None — it's trash |

### Tier 2: Safe Reductions (Configurable)
| Target | Typical Savings | Risk |
|--------|----------------|------|
| Duplicate files (same content) | 1-10 GB | Low — user-approved |
| Logs > 10 MB (truncated, not deleted) | 500 MB-3 GB | Low |
| `~/Downloads` > 30 days old | 1-5 GB | Medium |
| Xcode DerivedData | 5-20 GB | Low |
| Xcode old simulators | 2-8 GB | Low |
| Homebrew old versions | 2-10 GB | Low |

### Tier 3: Deep Clean (User-Approved)
| Target | Typical Savings | Risk |
|--------|----------------|------|
| Unused npm/yarn global packages | 500 MB-2 GB | Medium |
| Old VM disk images | 10-100 GB | High |
| Old Docker volumes (dangling) | 5-20 GB | High |
| Core dumps & crash reports | 100-500 MB | Low |

---

## 🎨 TUI Experience

### Phase 1: Scanning
```
╔══════════════════════════════════════════════════════╗
║  🧹 Digital Spring Clean                            ║
╠══════════════════════════════════════════════════════╣
║                                                      ║
║  🔍 Scanning your system...                          ║
║                                                      ║
║  Scanning ~/projects/           ██████░░░░  32%      ║
║  Scanning ~/Library/Caches/      ████░░░░░░  21%     ║
║  Scanning ~/Downloads/           ██░░░░░░░░   8%     ║
║  Scanning ~/.npm/cache/          ░░░░░░░░░░   0%     ║
║                                                      ║
║  Time elapsed: 12s | Estimated finish: 18s           ║
║                                                      ║
╚══════════════════════════════════════════════════════╝
```

### Phase 2: Findings Summary
```
╔══════════════════════════════════════════════════════╗
║     Category           │     Size     │   Risk       ║
╠══════════════════════════════════════════════════════╣
║  Docker images          │   18.4 GB   │  🟢 Zero     ║
║  Xcode DerivedData      │   12.7 GB   │  🟢 Low      ║
║  node_modules (orphan)  │    7.2 GB   │  🟢 Zero     ║
║  Downloads > 30d        │    3.8 GB   │  🟡 Medium   ║
║  Duplicate files        │    2.1 GB   │  🟢 Low      ║
║  NPM cache              │    1.9 GB   │  🟢 Zero     ║
║  Large logs             │    840 MB   │  🟢 Low      ║
║  Trash                  │    650 MB   │  ✅ None     ║
╠══════════════════════════════════════════════════════╣
║  ─────────────────────────────────                  ║
║  Total reclaimable:  47.6 GB                        ║
║                                                      ║
║  [A]ll  [S]kip risky  [I]nspect  [Q]uit             ║
╚══════════════════════════════════════════════════════╝
```

### Phase 3: Cleanup & Results
```
╔══════════════════════════════════════════════════════╗
║  ✅ Cleanup Complete!                                ║
║                                                      ║
║  📉 Before:  256.4 GB free of 1000 GB                ║
║  📈 After:   304.0 GB free of 1000 GB                ║
║  🎯 Freed:   47.6 GB recovered                       ║
║                                                      ║
║  Files deleted:     18,432                            ║
║  Files archived:      247                             ║
║  Files truncated:     142                             ║
║  Time elapsed:        4m 22s                         ║
║                                                      ║
║  💾 Undo log: /path/to/undo_log.jsonl                ║
║                                                      ║
╚══════════════════════════════════════════════════════╝
```

---

## 🛡 Safety Design

### Undo System
Every action (delete, truncate, archive) is logged to `undo_log.jsonl` **before** execution:
```json
{
  "action": "delete",
  "path": "/Users/joshua/projects/old/node_modules/.cache",
  "size_bytes": 4194304,
  "timestamp": "2024-01-15T10:30:00Z",
  "original_inode": 12345678
}
```

### Dry-Run Mode (Default)
- First run is **always** `--dry-run` unless `--confirm` is passed
- Shows findings without touching anything
- User must explicitly opt into actual cleanup

### Protection List
Never touch (unless explicitly overridden with `--force`):
- `~/Desktop/`
- `~/Documents/`
- `~/Pictures/`
- `~/Music/`
- `~/Movies/`
- Active git repos (open projects with recent commits)
- Anything in the user's `config.toml` exclusions

### Thresholds (Configurable)
- Files < 100 KB: never delete (not worth it)
- Downloads: only > 30 days old (configurable)
- Logs: truncate to 1MB, never delete completely
- Duplicates: show interactive picker (keep which copy?)

---

## 📊 Phases

### Phase 1: Core Scanner + Quick Wins (Week 1)
- [ ] TUI scaffold with Rich
- [ ] node_modules orphan detector (finds `node_modules/` not in active project dirs)
- [ ] `__pycache__` sweeper
- [ ] Docker dangling image/container cleanup
- [ ] Trash emptier
- [ ] Undo log system
- [ ] Dry-run mode (default)

### Phase 2: Smart Detectors (Week 2)
- [ ] Duplicate file finder (xxhash, chunk-based for large files)
- [ ] Log file bloater detector + safe truncation
- [ ] Downloads age-based cleanup
- [ ] Xcode/DerivedData detector
- [ ] Interactive approval UI

### Phase 3: Power Features (Week 3)
- [ ] Homebrew cleanup (old formulae, casks)
- [ ] NPM/Pnpm cache pruning
- [ ] Core dump/crash report cleaner
- [ ] Disk usage visualization (top directories tree)
- [ ] Scheduling (cron integration, "auto-clean weekly")

### Phase 4: Polish (Week 4)
- [ ] Before/after comparison charts
- [ ] Email/slack notification on completion
- [ ] Config file generator (`--init`)
- [ ] `--resume` (continue from previous scan)
- [ ] macOS native notification on completion

---

## 🧪 Success Metrics

| Metric | Target |
|--------|--------|
| Scan time (< 100GB home dir) | < 30s |
| Accuracy (nothing important deleted) | 100% |
| Undo reliability | Every action reversible |
| Dry-run preview accuracy | Matches actual cleanup exactly |
| Typical savings (dev machine) | 10-50 GB |
| Crash rate on permission errors | 0% (graceful skip + report) |

---

## 🚀 Quick Start

```bash
# Install
cd ~/projects/digital-spring-clean
uv venv && source .venv/bin/activate
uv pip install rich click psutil xxhash toml

# Generate config
python cmd/clean.py --init

# Scan only (dry-run, default)
python cmd/clean.py scan

# Scan + cleanup (interactive approval)
python cmd/clean.py scan --cleanup

# Aggressive mode (includes Tier 3)
python cmd/clean.py scan --aggressive

# Undo last cleanup
python cmd/clean.py undo

# Schedule weekly
python cmd/clean.py schedule --weekly --sunday-morning
```

---

## 💡 Special macOS Targets

- `~/Library/Containers/com.apple.Safari/Data/Library/Caches/CloudKit` (can be HUGE)
- `~/Library/Application Support/MobileSync/Backup/` (old iPhone backups, multi-GB)
- `~/Library/Developer/CoreSimulator/Devices/` (iOS simulators)
- `~/Library/Developer/Xcode/DerivedData/` (build caches)
- `~/Library/Caches/com.apple.Safari/` (browser cache)
- `~/Library/Mail/V5/MailData/EnrichedText` (Mail attachment cache)
- `/tmp/thumbs/` (Spotlight thumbnail cache)
- `~/node_modules/` (accidental global installs)
