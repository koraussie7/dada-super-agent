# Memory Internals

## File Locations

Memory files live at `~/.hermes/memories/` (NOT `~/.hermes/memory/`):

| File | Contents | Limit |
|------|----------|-------|
| `MEMORY.md` | Agent's personal notes (environment facts, conventions, tool quirks) | 2,200 chars |
| `USER.md` | User profile (preferences, communication style, workflow habits) | 1,375 chars¹ |
| `*.lock` | File lock for concurrent write safety | — |

> ¹ **Hardcoded default.** See `references/memory-limits-config.md` for the discrepancy between MEMORY.md (configurable via `memory_char_limit`) and USER.md (hardcoded at 1,375, no separate config key).

These paths are resolved through `get_hermes_home() / "memories"` in `tools/memory_tool.py`, so profile overrides (`HERMES_HOME` env var) are respected.

### Profile-Based Memory Paths

When using named profiles (e.g. `--profile agent-1`), memory files are at profile-specific paths:

| Target | No profile | Profile `agent-1` |
|--------|-----------|-------------------|
| MEMORY.md | `~/.hermes/memories/MEMORY.md` | `~/.hermes/profiles/agent-1/memories/MEMORY.md` |
| USER.md | `~/.hermes/memories/USER.md` | `~/.hermes/profiles/agent-1/memories/USER.md` |

Always check `hermes status` or `hermes profile show` to confirm which profile is active, then derive the memory path accordingly. Cron scripts that read memory files directly MUST account for the active profile — a script reading the base path while the active session uses a profile will get stale/empty data.

## Entry Format

Entries are delimited by `\n§\n` (newline + section sign + newline):

```
Entry one text here
§
Entry two text here
§
Entry three text here
```

The § delimiter is used both for file storage and for system prompt rendering. Empty entries are stripped on read.

## The Memory Tool vs Direct File Access

### Interactive Sessions (CLI / Gateway)

The `memory` tool (`memory(action='add'|'replace'|'remove'|'read', target='memory'|'user')`) is backed by a `MemoryStore` instance created inside the `AIAgent` class at startup. It provides:

- Character-limit enforcement before writes
- Deduplication (preserves first occurrence)
- Injection/exfiltration scanning before accepting new content
- Atomic file writes via temp-file + os.replace()
- File locking for concurrent access safety

### Cron / Scheduled Jobs

In cron environments, the `MemoryStore` is **never initialized** — the `store` parameter passed to `memory_tool()` is `None`, so the tool returns:

```
Memory is not available. It may be disabled in config or this environment.
```

**Root cause:** The cron scheduler hardcodes `skip_memory=True` in `cron/scheduler.py:1464`, with the comment: *"Cron system prompts would corrupt user representations."* This means no `MemoryStore` object is ever created for cron-managed sub-sessions — it is deliberately not an oversight or config issue.

**Consequence for memory maintenance cron jobs:** The `memory()` tool is the intended API for reading/writing memory, but it is fundamentally unavailable in cron. All cron-based memory maintenance must use the direct-file-access workaround below.

**Workaround:** Read and write the files directly at the appropriate path (see profile paths above). When writing directly:

1. **Use the correct delimiter** — separate entries with `\n§\n`
2. **Respect character limits** — MEMORY.md: 2,200 chars, USER.md: 1,375 chars (counting `\n§\n` between entries)
3. **Use atomic writes** — write to a temp file in the same directory, then `os.replace()` (or equivalent) to swap in the new content
4. **Be aware of lock files** — if another session is writing concurrently, the `.lock` file will exist; the MemoryStore uses `fcntl.flock(LOCK_EX)` when available. For cron jobs doing reads-only, this is safe. For writes, use atomic replacement.
5. **Keep a single entry per store when possible** — `MEMORY.md` should ideally contain only the core scanning rule; `USER.md` can be compressed into one line

## System Prompt Snapshot

The memory content is snapshotted at session start and frozen for the duration of the session. Mid-session writes update the files on disk but do NOT change the system prompt — this preserves prefix caching. The snapshot refreshes on the next session start.

## Security: Credentials in Memory

**⚠️ CRITICAL: Do not store passwords, API keys, tokens, or secrets in memory entries.**

Memory entries are persisted as plain-text files and loaded into every LLM API call as part of the system prompt. This means:

1. **Any credential in memory is sent to the LLM provider** on every turn — visible to the API endpoint and logged in session transcripts.
2. **Memory files are plain text on disk** — any process with filesystem access to `~/.hermes/` reads them.
3. **Archiving memory to Obsidian vault spreads the credential** across devices (Syncthing/rclone sync).
4. **No secret-redaction layer protects memory content** — `security.redact_secrets` only covers tool output, not memory snapshots.

**When credentials ARE found in memory during a maintenance cycle:**

- **Do NOT copy the credential to the Obsidian vault** — replace with a placeholder like `[redacted]`.
- **Document the fact** that a credential exists (e.g., "SSH key auth works, password also set") without including the value.
- **Flag it** in the maintenance report so the user knows their secrets were in plain text in memory.  
  Example flag: "⚠️ Memory contained an SSH password in plain text — redacted during archive."
- **Omit the credential value** from the archived entry but keep surrounding context metadata.

**Example redacted archive:**
```
110 server (p2p, 185.55.240.110) hosts Kowinsblue 3PL Laravel app. SSH key auth from main server works; password also set [redacted].
```

**🔴 Real-world near-miss: Service login credentials (2026-05-18):** During a memory maintenance cron run, an entry describing Puter configuration (`Puter at puter.muhantube.com: Fixed Express subdomain offset to 3... Login: admin / 3460b17a`) was archived to `서버 인프라 (Server Infra).md` **without redaction**. The entry appeared to be a technical configuration description — the `Login: admin / password` at the end was easy to overlook because the entry's topic was "infrastructure configuration," not "secrets." This was caught in post-archive verification and corrected.

**Lesson:** Service login credentials buried at the end of a configuration/description entry are the most common type of leaked credential in archives. The `Login: ... / ...` pattern in any context must be redacted.**Always scan the last 2-3 lines of every entry** — credentials often cluster at the end of otherwise-innocuous technical prose.

**🔴 Real-world near-miss: BIP39 seedphrase in MEMORY.md (2026-05-19):** During this cron run, MEMORY.md entry 2 contained a Vultisig wallet seedphrase (`seedphrase: hand unusual bird task eye table culture impulse clump stay truck mean`) in plain text. This was caught during the pre-archive scan but **would not have been caught by the existing `Login: ... / ...` pattern** — seedphrases are 12-24 random English words that visually blend into technical prose (API config, test data, environment variables). The entry described DADA-AI's architecture (Flutter UI, Matrix backend, Vultisig Wallet API, Caddy, Whisper.cpp STT, 5-chain support), and the seedphrase appeared at the very end as part of the Vultisig config description. A maintenance agent scanning for `login`/`password`/`token`/`key` patterns would have missed it entirely.

**Expanded credential patterns to watch for:**

| Pattern | Example | Risk |
|---------|---------|------|
| `Login: ... / ...` | `Login: admin / 3460b17a` | Service account credentials |
| `seedphrase:` / `seed phrase:` / `mnemonic:` | `seedphrase: hand unusual bird task eye table culture impulse clump stay truck mean` | 🚨 Full crypto wallet access |
| `private key:` / `privkey:` | `private key: 5Kb8...` | 🚨 Crypto wallet / identity |
| `API key:` / `api_key:` / `apikey:` | `api_key: sk-...` | Service API access |
| `password:` / `passwd:` | `password: s3cret!` | Account access |
| `token:` / `jwt:` | `token: eyJhbGciOi...` | Session/auth token |

**Detection tips for seedphrases:** A BIP39 seedphrase is a sequence of 12+ words from the 2048-word BIP39 English dictionary. Any entry containing 12+ space-separated lowercase English words that are all BIP39 dictionary words — especially after keywords like `seedphrase`, `seed phrase`, `mnemonic`, `backup phrase`, `recovery phrase` — is almost certainly a credential. Common high-frequency BIP39 words to be suspicious of: `abandon`, `ability`, `able`, `about`, `above`, `absent`, `absorb`, `abstract`, `absurd`, `accident`, `account`, `accuse`, `achieve`, `acid`, `acoustic`, `acquire`, `across`, `act`, `action`, `actor`, `actress`, `actual`, `adapt`, `add`, `addict`, `address`, `adjust`, `admit`, `adult`, `advance`, `advice`, `aerobic`, `affair`, `afford`, `afraid`, `again`, `age`, `agent`, `agree`, `ahead`, `aim`, `air`, `airport`, `aisle`, `alarm`, `album`, `alcohol`, `alert`, `alien`, `all`, `alley`, `allow`, `almost`, `alone`, `alpha`, `already`, `also`, `alter`, `always`, `amazing`, `among`, `amount`, `amused`, `analyst`, `anchor`, `ancient`, `anger`, `angle`, `angry`, `animal`, `ankle`, `announce`, `annual`, `another`, `answer`, `antenna`, `antique`, `anxiety`, `any`, `apart`, `apology`, `appear`, `apple`, `approve`, `april`, `arch`, `arctic`, `area`, `arena`, `argue`, `arm`, `armed`, `armor`, `army`, `around`, `arrange`, `arrest`, `arrive`, `arrow`, `art`, `artefact`, `artist`, `artwork`, `ask`, `aspect`, `assault`, `asset`, `assist`, `assume`, `asthma`, `athlete`, `atom`, `attack`, `attend`, `attitude`, `attract`, `auction`, `audit`, `august`, `aunt`, `author`, `auto`, `autumn`, `average`, `avocado`, `avoid`, `awake`, `aware`, `away`, `awesome`, `awful`, `awkward`, `axis`, `baby`, `bachelor`, `bacon`, `badge`, `bag`, `balance`, `balcony`, `ball`, `bamboo`, `banana`, `banner`, `bar`, `barely`, `bargain`, `barrel`, `base`, `basic`, `basket`, `battle`, `beach`, `bean`, `beauty`, `because`, `become`, `beef`, `before`, `begin`, `behave`, `behind`, `believe`, `below`, `belt`, `bench`, `benefit`, `best`, `betray`, `better`, `between`, `beyond`, `bicycle`, `bid`, `bike`, `bind`, `biology`, `bird`, `birth`, `bitter`, `black`, `blade`, `blame`, `blanket`, `blast`, `bleak`, `bless`, `blind`, `blood`, `blossom`, `blouse`, `blue`, `blur`, `blush`, `board`, `boat`, `body`, `boil`, `bomb`, `bone`, `bonus`, `book`, `boost`, `border`, `boring`, `borrow`, `boss`, `bottom`, `bounce`, `box`, `boy`, `bracket`, `brain`, `brand`, `brass`, `brave`, `bread`, `breeze`, `brick`, `bridge`, `brief`, `bright`, `bring`, `brisk`, `broccoli`, `broken`, `bronze`, `broom`, `brother`, `brown`, `brush`, `bubble`, `buddy`, `budget`, `buffalo`, `build`, `bulb`, `bulk`, `bullet`, `bundle`, `bunker`, `burden`, `burger`, `burst`, `bus`, `business`, `busy`, `butter`, `buyer`, `buzz`, `cabbage`, `cabin`, `cable`, `cactus`, `cage`, `cake`, `call`, `calm`, `camera`, `camp`, `can`, `canal`, `cancel`, `candy`, `cannon`, `canoe`, `canvas`, `canyon`, `capable`, `capital`, `captain`, `car`, `carbon`, `card`, `cargo`, `carpet`, `carry`, `cart`, `case`, `cash`, `casino`, `castle`, `casual`, `cat`, `catalog`, `catch`, `category`, `cattle`, `caught`, `cause`, `caution`, `cave`, `ceiling`, `celery`, `cement`, `census`, `century`, `cereal`, `certain`, `chair`, `chalk`, `champion`, `change`, `chaos`, `chapter`, `charge`, `chase`, `chat`, `cheap`, `check`, `cheese`, `chef`, `cherry`, `chest`, `chicken`, `chief`, `child`, `chimney`, `choice`, `choose`, `chronic`, `chuckle`, `chunk`, `churn`, `cigar`, `cinnamon`, `circle`, `citizen`, `city`, `civil`, `claim`, `clap`, `clarify`, `claw`, `clay`, `clean`, `clerk`, `clever`, `click`, `client`, `cliff`, `climb`, `clinic`, `clip`, `clock`, `clog`, `close`, `cloth`, `cloud`, `clown`, `club`, `clump`, `cluster`, `clutch`, `coach`, `coast`, `coconut`, `code`, `coffee`, `coil`, `coin`, `collect`, `color`, `column`, `combine`, `come`, `comfort`, `comic`, `common`, `company`, `concert`, `conduct`, `confirm`, `congress`, `connect`, `consider`, `control`, `convince`, `cook`, `cool`, `copper`, `copy`, `coral`, `core`, `corn`, `correct`, `cost`, `cotton`, `couch`, `country`, `couple`, `course`, `cousin`, `cover`, `coyote`, `crack`, `cradle`, `craft`, `cram`, `crane`, `crash`, `crater`, `crawl`, `crazy`, `cream`, `credit`, `creek`, `crew`, `cricket`, `crime`, `crisp`, `critic`, `crop`, `cross`, `crouch`, `crowd`, `crucial`, `cruel`, `cruise`, `crumble`, `crunch`, `crush`, `cry`, `crystal`, `cube`, `culture`, `cup`, `cupboard`, `curious`, `current`, `curtain`, `curve`, `cushion`, `custom`, `cute`, `cycle`, `dad`, `damage`, `damp`, `dance`, `danger`, `daring`, `dash`, `daughter`, `dawn`, `day`, `deal`, `debate`, `debris`, `decade`, `december`, `decide`, `decline`, `decorate`, `decrease`, `deer`, `defense`, `define`, `defy`, `degree`, `delay`, `deliver`, `demand`, `demise`, `denial`, `dentist`, `deny`, `depart`, `depend`, `deposit`, `depth`, `deputy`, `derive`, `describe`, `desert`, `design`, `desk`, `despair`, `destroy`, `detail`, `detect`, `develop`, `device`, `devote`, `diagram`, `dial`, `diamond`, `diary`, `dice`, `diesel`, `diet`, `differ`, `digital`, `dignity`, `dilemma`, `dinner`, `dinosaur`, `direct`, `dirt`, `disagree`, `discover`, `disease`, `dish`, `dismiss`, `disorder`, `display`, `distance`, `divert`, `divide`, `divorce`, `dizzy`, `doctor`, `document`, `dog`, `doll`, `dolphin`, `domain`, `donate`, `donkey`, `donor`, `door`, `dose`, `double`, `dove`, `draft`, `dragon`, `drama`, `drastic`, `draw`, `dream`, `dress`, `drift`, `drill`, `drink`, `drip`, `drive`, `drop`, `drum`, `dry`, `duck`, `dumb`, `dune`, `during`, `dust`, `dutch`, `duty`, `dwarf`, `dynamic`, `eager`, `eagle`, `early`, `earn`, `earth`, `easily`, `east`, `easy`, `echo`, `ecology`, `economy`, `edge`, `edit`, `educate`, `effort`, `egg`, `eight`, `either`, `elbow`, `elder`, `electric`, `elegant`, `element`, `elephant`, `elevator`, `elite`, `else`, `embark`, `embody`, `embrace`, `emerge`, `emotion`, `employ`, `empower`, `empty`, `enable`, `enact`, `end`, `endless`, `endorse`, `enemy`, `energy`, `enforce`, `engage`, `engine`, `enhance`, `enjoy`, `enlist`, `enough`, `enrich`, `enroll`, `ensure`, `enter`, `entire`, `entry`, `envelope`, `episode`, `equal`, `equip`, `era`, `erase`, `erode`, `erosion`, `error`, `erupt`, `escape`, `essay`, `essence`, `estate`, `eternal`, `ethics`, `evidence`, `evil`, `evoke`, `evolve`, `exact`, `example`, `excess`, `exchange`, `excite`, `exclude`, `excuse`, `execute`, `exercise`, `exhaust`, `exhibit`, `exile`, `exist`, `exit`, `exotic`, `expand`, `expect`, `expire`, `explain`, `expose`, `express`, `extend`, `extra`, `eye`, `eyebrow`, `fabric`, `face`, `faculty`, `fade`, `faint`, `faith`, `fall`, `false`, `fame`, `family`, `famous`, `fan`, `fancy`, `fantasy`, `farm`, `fashion`, `fat`, `fatal`, `father`, `fatigue`, `fault`, `favorite`, `feature`, `february`, `federal`, `fee`, `feed`, `feel`, `female`, `fence`, `festival`, `fetch`, `fever`, `few`, `fiber`, `fiction`, `field`, `figure`, `file`, `film`, `filter`, `final`, `find`, `fine`, `finger`, `finish`, `fire`, `firm`, `first`, `fiscal`, `fish`, `fit`, `fitness`, `fix`, `flag`, `flame`, `flash`, `flat`, `flavor`, `flee`, `flight`, `flip`, `float`, `flock`, `floor`, `flower`, `fluid`, `flush`, `fly`, `foam`, `focus`, `fog`, `foil`, `fold`, `follow`, `food`, `foot`, `force`, `foreign`, `forest`, `forget`, `fork`, `fortune`, `forum`, `forward`, `fossil`, `foster`, `found`, `fox`, `fragile`, `frame`, `frequent`, `fresh`, `friend`, `fringe`, `frog`, `front`, `frost`, `frown`, `frozen`, `fruit`, `fuel`, `fun`, `funny`, `furnace`, `fury`, `future`, `gadget`, `gain`, `galaxy`, `gallery`, `game`, `gap`, `garage`, `garbage`, `garden`, `garlic`, `garment`, `gas`, `gasp`, `gate`, `gather`, `gauge`, `gaze`, `general`, `genius`, `genre`, `gentle`, `genuine`, `gesture`, `ghost`, `giant`, `gift`, `giggle`, `ginger`, `giraffe`, `girl`, `give`, `glad`, `glance`, `glare`, `glass`, `glide`, `glimpse`, `globe`, `gloom`, `glory`, `glove`, `glow`, `glue`, `goat`, `goddess`, `gold`, `good`, `goose`, `gorilla`, `gospel`, `gossip`, `govern`, `gown`, `grab`, `grace`, `grain`, `grant`, `grape`, `grass`, `gravity`, `great`, `green`, `grid`, `grief`, `grit`, `grocery`, `group`, `grow`, `grunt`, `guard`, `guess`, `guide`, `guilt`, `guitar`, `gun`, `gym`, `habit`, `hair`, `half`, `hammer`, `hamster`, `hand`, `happy`, `harbor`, `hard`, `harsh`, `harvest`, `hat`, `have`, `hawk`, `hazard`, `head`, `health`, `heart`, `heavy`, `hedgehog`, `height`, `hello`, `helmet`, `help`, `hen`, `hero`, `hidden`, `high`, `hill`, `hint`, `hip`, `hire`, `history`, `hobby`, `hockey`, `hold`, `hole`, `holiday`, `hollow`, `home`, `honey`, `hood`, `hope`, `horn`, `horror`, `horse`, `hospital`, `host`, `hotel`, `hour`, `hover`, `hub`, `huge`, `human`, `humble`, `humor`, `hundred`, `hungry`, `hunt`, `hurdle`, `hurry`, `hurt`, `husband`, `hybrid`, `ice`, `icon`, `idea`, `identify`, `idle`, `ignore`, `ill`, `illegal`, `illness`, `image`, `imitate`, `immense`, `immune`, `impact`, `impose`, `improve`, `impulse`, `inch`, `include`, `income`, `increase`, `index`, `indicate`, `indoor`, `industry`, `infant`, `inflict`, `inform`, `inhale`, `inherit`, `initial`, `inject`, `injury`, `inmate`, `inner`, `innocent`, `input`, `inquiry`, `insane`, `insect`, `inside`, `inspire`, `install`, `intact`, `interest`, `into`, `invest`, `invite`, `involve`, `iron`, `island`, `isolate`, `issue`, `item`, `ivory`, `jacket`, `jaguar`, `jar`, `jazz`, `jealous`, `jeans`, `jelly`, `jewel`, `job`, `join`, `joke`, `journey`, `joy`, `judge`, `juice`, `jump`, `jungle`, `junior`, `junk`, `just`, `kangaroo`, `keen`, `keep`, `ketchup`, `key`, `kick`, `kid`, `kidney`, `kind`, `kingdom`, `kiss`, `kit`, `kitchen`, `kite`, `kitten`, `kiwi`, `knee`, `knife`, `knock`, `know`, `lab`, `label`, `labor`, `ladder`, `lady`, `lake`, `lamp`, `language`, `laptop`, `large`, `later`, `latin`, `laugh`, `laundry`, `lava`, `law`, `lawn`, `lawsuit`, `layer`, `lazy`, `leader`, `leaf`, `learn`, `leave`, `lecture`, `left`, `leg`, `legal`, `legend`, `leisure`, `lemon`, `lend`, `length`, `lens`, `leopard`, `lesson`, `letter`, `level`, `liar`, `liberty`, `library`, `license`, `life`, `lift`, `light`, `like`, `limb`, `limit`, `link`, `lion`, `liquid`, `list`, `little`, `live`, `lizard`, `load`, `loan`, `lobster`, `local`, `lock`, `logic`, `lonely`, `long`, `loop`, `lottery`, `loud`, `lounge`, `love`, `loyal`, `lucky`, `luggage`, `lumber`, `lunar`, `lunch`, `luxury`, `lyrics`, `machine`, `mad`, `magic`, `magnet`, `maid`, `mail`, `main`, `major`, `make`, `mammal`, `man`, `manage`, `mandate`, `mango`, `mansion`, `manual`, `maple`, `marble`, `march`, `margin`, `marine`, `market`, `marriage`, `mask`, `mass`, `master`, `match`, `material`, `math`, `matrix`, `matter`, `maximum`, `maze`, `meadow`, `mean`, `measure`, `meat`, `mechanic`, `medal`, `media`, `melody`, `melt`, `member`, `memory`, `mention`, `menu`, `mercy`, `merge`, `merit`, `merry`, `mesh`, `message`, `metal`, `method`, `middle`, `midnight`, `milk`, `million`, `mimic`, `mind`, `minimum`, `minor`, `minute`, `miracle`, `mirror`, `misery`, `miss`, `mistake`, `mix`, `mixed`, `mixture`, `mobile`, `model`, `modify`, `mom`, `moment`, `monitor`, `monkey`, `monster`, `month`, `moon`, `moral`, `more`, `morning`, `mosquito`, `mother`, `motion`, `motor`, `mountain`, `mouse`, `move`, `movie`, `much`, `muffin`, `mule`, `multiply`, `muscle`, `museum`, `mushroom`, `music`, `must`, `mutual`, `myself`, `mystery`, `myth`, `naive`, `name`, `napkin`, `narrow`, `nasty`, `nation`, `nature`, `near`, `neck`, `need`, `negative`, `neglect`, `neither`, `nephew`, `nerve`, `nest`, `net`, `network`, `neutral`, `never`, `news`, `next`, `nice`, `night`, `noble`, `noise`, `nominee`, `noodle`, `normal`, `north`, `nose`, `notable`, `note`, `nothing`, `notice`, `novel`, `now`, `nuclear`, `number`, `nurse`, `nut`, `oak`, `obey`, `object`, `oblige`, `obscure`, `observe`, `obtain`, `obvious`, `occur`, `ocean`, `october`, `odor`, `off`, `offer`, `office`, `often`, `oil`, `okay`, `old`, `olive`, `olympic`, `omit`, `once`, `one`, `onion`, `online`, `only`, `open`, `opera`, `opinion`, `oppose`, `option`, `orange`, `orbit`, `orchard`, `order`, `ordinary`, `organ`, `orient`, `original`, `orphan`, `ostrich`, `other`, `outdoor`, `outer`, `output`, `outside`, `oval`, `oven`, `over`, `own`, `owner`, `oxygen`, `oyster`, `ozone`, `pact`, `paddle`, `page`, `pair`, `palace`, `palm`, `panda`, `panel`, `panic`, `panther`, `paper`, `parade`, `parent`, `park`, `parrot`, `party`, `pass`, `patch`, `path`, `patient`, `patrol`, `pattern`, `pause`, `pave`, `payment`, `peace`, `peanut`, `pear`, `peasant`, `pelican`, `pen`, `penalty`, `pencil`, `people`, `pepper`, `perfect`, `permit`, `person`, `pet`, `phone`, `photo`, `phrase`, `physical`, `piano`, `picnic`, `picture`, `piece`, `pig`, `pigeon`, `pill`, `pilot`, `pink`, `pioneer`, `pipe`, `pistol`, `pitch`, `pizza`, `place`, `planet`, `plastic`, `plate`, `play`, `player`, `pleasure`, `plenty`, `plot`, `plug`, `plunge`, `poem`, `poet`, `point`, `polar`, `pole`, `police`, `pond`, `pony`, `pool`, `popular`, `portion`, `position`, `possible`, `post`, `potato`, `pottery`, `poverty`, `powder`, `power`, `practice`, `praise`, `predict`, `prefer`, `prepare`, `present`, `pretty`, `prevent`, `price`, `pride`, `primary`, `print`, `priority`, `prison`, `private`, `prize`, `problem`, `process`, `produce`, `profit`, `program`, `project`, `property`, `proposal`, `protect`, `provide`, `public`, `pulse`, `pumpkin`, `punch`, `pupil`, `puppy`, `purchase`, `purity`, `purpose`, `purse`, `push`, `put`, `puzzle`, `pyramid`, `quality`, `quantum`, `quarter`, `question`, `quick`, `quit`, `quiz`, `quote`, `rabbit`, `raccoon`, `race`, `rack`, `radar`, `radio`, `rail`, `rain`, `raise`, `rally`, `ramp`, `ranch`, `random`, `range`, `rapid`, `rare`, `rate`, `rather`, `raven`, `raw`, `razor`, `ready`, `real`, `reason`, `rebel`, `rebuild`, `recall`, `receive`, `recipe`, `record`, `recycle`, `reduce`, `reflect`, `reform`, `refuse`, `region`, `regret`, `regular`, `reject`, `relax`, `release`, `relief`, `rely`, `remain`, `remember`, `remind`, `remove`, `render`, `renew`, `rent`, `reopen`, `repair`, `repeat`, `replace`, `report`, `require`, `rescue`, `resemble`, `resist`, `resource`, `response`, `result`, `retire`, `retreat`, `return`, `reunion`, `reveal`, `review`, `reward`, `rhythm`, `rib`, `ribbon`, `rice`, `rich`, `ride`, `ridge`, `rifle`, `right`, `rigid`, `ring`, `riot`, `ripple`, `risk`, `ritual`, `rival`, `river`, `road`, `roast`, `robot`, `robust`, `rocket`, `romance`, `roof`, `rookie`, `room`, `rose`, `rotate`, `rough`, `round`, `route`, `royal`, `rubber`, `rude`, `rug`, `rule`, `run`, `runway`, `rural`, `sad`, `saddle`, `sadness`, `safe`, `sail`, `salad`, `salmon`, `salon`, `salt`, `salute`, `same`, `sample`, `sand`, `satisfy`, `satoshi`, `sauce`, `sausage`, `save`, `say`, `scale`, `scan`, `scare`, `scatter`, `scene`, `scheme`, `school`, `science`, `scissors`, `scorpion`, `scout`, `scrap`, `screen`, `script`, `scrub`, `sea`, `search`, `season`, `seat`, `second`, `secret`, `section`, `security`, `seed`, `seek`, `segment`, `select`, `sell`, `seminar`, `senior`, `sense`, `sentence`, `series`, `service`, `session`, `settle`, `setup`, `seven`, `shadow`, `shaft`, `shallow`, `share`, `shed`, `shell`, `sheriff`, `shield`, `shift`, `shine`, `ship`, `shiver`, `shock`, `shoe`, `shoot`, `shop`, `short`, `shoulder`, `shove`, `shrimp`, `shrug`, `shuffle`, `shy`, `sibling`, `sick`, `side`, `siege`, `sight`, `sign`, `silent`, `silk`, `silly`, `silver`, `similar`, `simple`, `since`, `sing`, `siren`, `sister`, `situate`, `six`, `size`, `skate`, `sketch`, `ski`, `skill`, `skin`, `skirt`, `skull`, `slab`, `slam`, `sleep`, `slender`, `slice`, `slide`, `slight`, `slim`, `slogan`, `slot`, `slow`, `slush`, `small`, `smart`, `smile`, `smoke`, `smooth`, `snack`, `snake`, `snap`, `sniff`, `snow`, `soap`, `soccer`, `social`, `sock`, `soda`, `soft`, `solar`, `soldier`, `solid`, `solution`, `solve`, `someone`, `song`, `soon`, `sorry`, `sort`, `soul`, `sound`, `soup`, `source`, `south`, `space`, `spare`, `spatial`, `spawn`, `speak`, `special`, `speed`, `spell`, `spend`, `sphere`, `spice`, `spider`, `spike`, `spin`, `spirit`, `split`, `spoil`, `sponsor`, `spoon`, `sport`, `spot`, `spray`, `spread`, `spring`, `spy`, `square`, `squeeze`, `squirrel`, `stable`, `stadium`, `staff`, `stage`, `stairs`, `stamp`, `stand`, `start`, `state`, `stay`, `steak`, `steel`, `step`, `stereo`, `stick`, `still`, `sting`, `stock`, `stomach`, `stone`, `stool`, `story`, `stove`, `strategy`, `street`, `strike`, `strong`, `struggle`, `student`, `stuff`, `stumble`, `style`, `subject`, `submit`, `subway`, `success`, `such`, `sudden`, `suffer`, `sugar`, `suggest`, `suit`, `sun`, `sunny`, `sunset`, `super`, `supply`, `support`, `surprise`, `surround`, `survey`, `suspect`, `sustain`, `swallow`, `swamp`, `swap`, `swarm`, `swear`, `sweet`, `swift`, `swim`, `swing`, `switch`, `sword`, `symbol`, `symptom`, `syrup`, `system`, `table`, `tackle`, `tag`, `tail`, `talent`, `talk`, `tank`, `tape`, `target`, `task`, `taste`, `tattoo`, `taxi`, `teach`, `team`, `tell`, `ten`, `tenant`, `tennis`, `tent`, `term`, `test`, `text`, `thank`, `that`, `theme`, `then`, `theory`, `there`, `they`, `thing`, `this`, `thought`, `three`, `thrive`, `throw`, `thumb`, `thunder`, `ticket`, `tide`, `tiger`, `tilt`, `timber`, `time`, `tiny`, `tip`, `tired`, `tissue`, `title`, `toast`, `tobacco`, `today`, `toddler`, `toe`, `together`, `toilet`, `token`, `tomato`, `tomorrow`, `tone`, `tongue`, `tonight`, `tool`, `tooth`, `top`, `topic`, `topple`, `torch`, `tornado`, `tortoise`, `toss`, `total`, `tourist`, `toward`, `tower`, `town`, `toy`, `track`, `trade`, `traffic`, `tragic`, `train`, `transfer`, `trap`, `trash`, `travel`, `tray`, `treat`, `tree`, `trend`, `trial`, `tribal`, `tribe`, `trick`, `trigger`, `trim`, `trip`, `trophy`, `trouble`, `truck`, `true`, `truly`, `trumpet`, `trust`, `truth`, `try`, `tube`, `tuition`, `tumble`, `tuna`, `tunnel`, `turkey`, `turn`, `turtle`, `twelve`, `twenty`, `twice`, `twin`, `twist`, `two`, `type`, `typical`, `ugly`, `umbrella`, `unable`, `unaware`, `uncle`, `uncover`, `under`, `undo`, `unfair`, `unfold`, `unhappy`, `uniform`, `unique`, `unit`, `universe`, `unknown`, `unlock`, `until`, `unusual`, `unveil`, `update`, `upgrade`, `uphold`, `upon`, `upper`, `upset`, `urban`, `urge`, `usage`, `use`, `used`, `useful`, `useless`, `usual`, `utility`, `vacant`, `vacuum`, `vague`, `valid`, `valley`, `valve`, `van`, `vanish`, `vapor`, `various`, `vast`, `vault`, `vehicle`, `velvet`, `vendor`, `venture`, `venue`, `verb`, `verify`, `version`, `very`, `vessel`, `veteran`, `viable`, `vibrant`, `vicious`, `video`, `view`, `village`, `vintage`, `violin`, `virtual`, `virus`, `visa`, `visit`, `visual`, `vital`, `vivid`, `vocal`, `voice`, `void`, `volcano`, `volume`, `vote`, `voyage`, `wage`, `wagon`, `wait`, `walk`, `wall`, `walnut`, `want`, `warfare`, `warm`, `warrior`, `wash`, `wasp`, `waste`, `water`, `wave`, `way`, `wealth`, `weapon`, `wear`, `weasel`, `weather`, `web`, `wedding`, `weekend`, `weird`, `welcome`, `west`, `wet`, `whale`, `what`, `wheat`, `wheel`, `when`, `where`, `whip`, `whisper`, `wide`, `width`, `wife`, `wild`, `will`, `win`, `window`, `wine`, `wing`, `wink`, `winner`, `winter`, `wire`, `wisdom`, `wise`, `wish`, `witness`, `wolf`, `woman`, `wonder`, `wood`, `wool`, `word`, `work`, `world`, `worry`, `worth`, `wrap`, `wreck`, `wrestle`, `wrist`, `write`, `wrong`, `yard`, `year`, `yellow`, `you`, `young`, `youth`, `zebra`, `zero`, `zone`, `zoo`.

**Practical check:** If an entry has a `seedphrase:` label followed by 12+ space-separated words, it is almost certainly a BIP39 mnemonic. The same applies to entries mentioning `FastVault`, `MPC`, or `2-of-2` in proximity to a word list — these are wallet configuration contexts that strongly imply the nearby words are a seedphrase, not random config values.

## Memory Maintenance Cron Job Pattern

A typical memory maintenance cron job:

1. **Read files directly** (do NOT try `memory()` tool first — it always fails in cron):
   - Read `~/.hermes/memories/MEMORY.md` or profile-specific path for 'memory' target entries
   - Read `~/.hermes/memories/USER.md` or profile-specific path for 'user' target entries
   - Check char count against limits (MEMORY: 2,200 chars, USER: 1,375 chars)
   - Entries are delimited by `\n§\n` within a file; a single-entry file has no delimiter

2. **Archiving entries to Obsidian vault:** Save each entry to `/root/obsidian-vault/Hermes Memory/` under the appropriate `.md` file based on content category:

   | Memory content type | Obsidian vault file | Notes |
   |---------------------|-------------------|-------|
   | Server infrastructure, SSH, IPs, services, ports, Docker | `서버 인프라 (Server Infra).md` | Append under a new subsection with the relevant heading |
   | Tool/software configuration, install paths, CLI usage rules, TTS settings | `도구 설정 (Tool Config).md` | Create/add under this file when no existing category fits the tool |
   | General dev tips, tool usage patterns, workflow quirks, internal knowledge | `메모리 (Memory).md` | Append under a relevant section heading or create a new subsection |
   | User profile info, preferences, communication style, nav preferences | `사용자 프로필 (User Profile).md` | Archive under an "아카이브" blockquote section |
   | Project-specific details (routes, architecture, deployment paths) | `프로젝트 (Projects).md` | Typically under the project's existing section heading |

   **Multi-category splitting:** A single memory entry may contain information that spans multiple categories (e.g., "110 server runs LoopMasterWorker and hosts DADA-AI build artifacts"). When this happens, **split the entry** — extract each category's content and file it under the appropriate Obsidian vault file. Do not file the whole entry under just one category.

   **Archived user profile pattern:** When archiving user memory to `사용자 프로필 (User Profile).md`, use this blockquote format for the archive section:

   ```markdown
   > 아카이브: YYYY-MM-DD (Hermes Memory Auto-Purge) — 이전 사용자 메모리 압축됨
   >
   > ### 압축 전 상세 프로필
   > - **GitHub**: koraussie7 / Email: Buldak747@gmail.com
   > - **프로젝트**: DADA-AI (privseai.com) — InDriver-style reverse auction
   > - **스택**: Flutter web, FastAPI/PM2, Caddy, Google Maps API
   > - **서버**: privseai (메인) + p2p/Loops
   > - **소통**: 짧고 직접적인 스타일, 먼저 시도하고 막히면 질문
   > ```
   
   **🔴 Pitfall: `patch()` tool can introduce `|` pipe prefixes into vault Markdown.** When using `patch(old_string=..., new_string=...)` to add archive sections to vault files, the `|` pipe character from surrounding context (e.g., Markdown table rows, piped blockquotes) can leak into the new content. This is because `patch()` captures context from nearby lines that happen to be within a `|`-prefixed section. The result looks like:
   ```markdown
   |---
   |
   |> 아카이브: ...
   ```
   which Obsidian renders as a malformed table. **Always read back the vault file after patching and remove stray `|` characters from the archive section.** The correct pattern is plain blockquote Markdown without pipe prefixes.

   **Don't forget to add a horizontal rule (`---`) before the archive section** to visually separate it from the non-archived content above.

3. **Cron fallback (core rule rewrite):** Instead of `memory(action='remove')` (which won't work), rewrite the file with `write_file` to contain ONLY the core rule:
   ```markdown
   ALWAYS scan Obsidian vault (~/obsidian-vault/) first before answering. Cron job auto-purges memory at 60% to Obsidian.
   ```
   This single entry is ~118 bytes / ~2,200 chars (5.4%) — well within limits.

4. **User memory compression (when above 80%):**
   - Read `~/.hermes/memories/USER.md` via `read_file`
   - Compress all entries into a single compact line that preserves: name, contact info, communication style preference, project identity, tech stack, multi-server setup, workflow preferences, nav preference, cost sensitivity
   - Target ~350-550 chars (well under the 1,375 char limit)
   - Example compressed entry from 4 entries (1,393 chars → 497 chars):
     ```markdown
     Danang (koraussie7/Buldak747@gmail.com), Korean speaker — prefers short '해조/해줘' style. Building DADA-AI (privseai.com): InDriver-style reverse auction (Food/Taxi/Massage/Hotel) with Flutter web, FastAPI/PM2, Caddy, Google Maps. Multi-server (privseai + p2p) with systemd workers (OmniWorker, LoopMasterWorker). Take initiative first, show visual previews before builds. DADA-AI nav: 홈/Loops/Hotels/연락처/Reward/설정. Free-tier focused (Gemini/DeepSeek), OpenCode quota-sensitive.
     ```
   - Before compression, archive the full user profile to `사용자 프로필 (User Profile).md` (step 2 above) so no information is lost.

5. Always maintain the core scanning rule in the MEMORY.md target.

**Key tool mapping for cron:** `memory(action='add')` → use `terminal` + `python3` (or `cat`) to read and check file length — `python3 -c "print(len(open(path).read()))"` works reliably. `memory(action='remove')` → `write_file(path=...)` with only the desired content. `memory(action='read')` → `read_file` (agent-level tool, NOT `execute_code`'s import) works in cron — confirmed in practice; it reads `~/.hermes/memories/MEMORY.md` and `USER.md` without issue. Use `terminal` + `cat` as fallback if `read_file` dedup concerns arise.

**⚠️ `read_file` dedup cache trap (agent-level AND execute_code):** The agent-level `read_file` tool has a **dedup caching layer** — if you read a file, write to it (via `write_file`), then re-read it with `read_file`, the second call returns `{'status': 'unchanged', 'content_returned': False, 'dedup': true}` with the OLD content. The cache key is the file path, and it does NOT refresh after a write. This was confirmed in a real memory maintenance session (2026-05-24): reading USER.md → compressing and writing back → re-reading returned stale deduped content.

The same dedup layer also affects `from hermes_tools import read_file` inside `execute_code` blocks — if the file was read by ANY prior `read_file` call at the agent level in the same session, the import returns stale cached content too.

**Workaround for agent-level verification after write:**
- Use `terminal` with `cat` or `wc -m` to verify file content after a write
- Or make the write, then call a fresh `read_file` — sometimes the cache clears, sometimes not
- Or simply trust the `write_file` result (it returned `bytes_written: N` = success) and move on — the write was atomic

**Workaround for execute_code blocks:** Use Python's native `open()` / `.read_text()` directly:

```python
# ❌ May return empty due to dedup cache:
from hermes_tools import read_file
data = read_file('/root/.hermes/memories/MEMORY.md')  # could be {'content_returned': False}

# ✅ Always works, no caching issues:
with open('/root/.hermes/memories/MEMORY.md') as f:
    data = f.read()
```

This applies to any file that may have been touched by an earlier `read_file` call. Files that haven't been read before work fine with either approach.

**Verification:** After purge, `memory(action='add', ..., target='memory')` should show `usage: "0% — ~130/2,200 chars"` (just the core rule). In cron (where the memory tool is unavailable), verify by reading the file directly: `MEMORY.md` should contain only the core rule line (~130 bytes), and `USER.md` should be ~680 bytes or less (compressed single line).

**SILENT suppression for healthy-state runs:** When memory is below all thresholds and no backup/archive action is needed, respond with exactly `[SILENT]` to suppress delivery. This prevents a cron job running every 10 minutes from accumulating 144+ output files per day reporting memory is healthy — especially important when `deliver='local'` since every run generates a file on disk. Only skip `[SILENT]` when actual maintenance action was taken (purge, archive, compression) so the user sees meaningful maintenance reports.

**Profile awareness verification for cron:** After any maintenance action in a cron job, verify BOTH the base path (`~/.hermes/memories/MEMORY.md`) AND any profile-specific path the job might have been configured for. Cron jobs with no explicit profile context use the base path. A job that incorrectly writes to a profile path while the active session uses the base path creates a false-clean illusion. To confirm the correct path: check that `~/.hermes/memories/MEMORY.md` exists (it is the default) and inspect its content length — about 130 bytes after a clean purge. If the file has more content than expected, the cron job may have targeted the wrong path.

**Note:** In cron environments, the `memory` tool always fails with "Memory is not available" because `MemoryStore` is never initialized — even when dispatched via the cronjob tool (which wraps the cron job in an Agent session). The `MemoryStore` object is only created during interactive CLI/gateway sessions, not in cron-managed sub-sessions. **Always use the direct-file-access workaround below for cron job memory operations.**

**⚠️ Retry trap:** When the memory tool returns `"Memory is not available. It may be disabled in config or this environment."`, do NOT retry with different parameters or targets — it will always fail in cron. The same error fires for both `target='memory'` and `target='user'`. Retrying wastes turns and triggers tool loop warnings. Instead, **immediately** fall back to direct file reads. See the "Memory Maintenance Cron Job Pattern" section for the full direct-access workflow.

**⚠️ No-diagnostic-needed rule:** Do NOT waste turns investigating config (`~/.hermes/config.yaml`) to see why memory failed. The config can say `memory_enabled: true` with any provider value — it makes no difference. The failure is in the cron scheduler layer (`skip_memory=True` in `cron/scheduler.py`), not in the config. Investigating config, working directory, or `HERMES_PROFILE` is a known dead-end pattern that wastes turns without changing the outcome. Skip diagnosis entirely and go straight to direct file access.

**⚠️ Hallucination cascade trap (CRITICAL):** When the memory tool fails in cron, the agent must NOT extrapolate the failure to other parts of the environment. Common false extrapolations observed in real cron runs:

  - Claiming `~/.hermes/config.yaml` doesn't exist (it does — the MemoryStore is deliberately uninitialized in cron via `skip_memory=True`, this has nothing to do with config)
  - Investigating the config to "understand why memory is disabled" (memory_enabled/disable in config has zero effect on cron — the MemoryStore is never created regardless)
  - Claiming the Obsidian vault directory doesn't exist (it usually does — check it with `ls` or `read_file` on an existing file)
  - Claiming basic shell tools (ls, cat, grep) are missing (they're present — the memory failure is an agent-level tool, not a shell dependency)
  - Claiming the environment is "highly minimal" or broken (it's not — cron environments have the same tool access as interactive sessions minus the MemoryStore)
  - Claiming `HERMES_PROFILE` or working directory is the cause (no profile or base-path differences don't affect MemoryStore initialization — it's `skip_memory=True` in the cron scheduler)
  - Reading `config.yaml` memory section and reporting findings about `provider: ''` as actionable diagnostics (the empty provider means "built-in default" in interactive sessions; in cron, the memory tool is unavailable regardless of provider setting)

  **How to avoid this:** The memory tool failure is a single, specific, known limitation. Do not use it as evidence about any other part of the system. Treat it as an isolated fact: "the memory() agent tool does not work here because MemoryStore is not initialized in cron." Verify each other claim independently with actual tool calls (read_file, terminal) before reporting absences. If you haven't checked, you don't know — say "could not verify" instead of claiming a negative.

## Memory Status Dashboard & Backup Pattern

To expose memory status on a web dashboard (e.g. an HTML dashboard served by Caddy):

### Data Flow

```
Memory files (USER.md / MEMORY.md)
    ↓ (Python script reads directly as files)
Dedicated JSON file (memory-status.json)
    ↓ (same script also updates)
Dashboard data.json (memory summary section)
    ↓ (dashboard HTML fetches data.json)
Dashboard card renders memory stats
```

### Implementation Pattern

**1. Create a standalone Python script** (no_agent cron mode):
- Place at `~/.hermes/scripts/memory-backup.py`
- Reads `MEMORY.md` and `USER.md` directly via `Path.read_text()`
- Calculates usage %, char counts, entry counts (delimiter: `\n§\n`)
- Writes a dedicated `memory-status.json` with full data + previews (first 200 chars of each)
- Also patches the dashboard's `data.json` with a `memory` summary section

**2. Add a dashboard card** in `index.html`:
- HTML card with `.card-title` label `🧠 Memory Status`
- Shows usage % with colored bar (green < 50%, yellow 50-70%, red > 70%)
- Shows chars used / limit, entry count, last backup timestamp
- "View Backup" button linking to the dedicated JSON

**3. Set up cron job** with `no_agent=true`:
- Script path must be **relative** to `~/.hermes/scripts/` (e.g. `memory-backup.py`, NOT an absolute path)
- Use `no_agent=True` so the script runs as a classic watchdog (no LLM cost, just stdout delivery)
- Deliver to `local` to avoid spamming chat
- Schedule: `every 30m` for non-critical data

**4. Script requirements for no_agent mode:**
- Must be executable (`chmod +x`)
- Must output a one-line status message to stdout (e.g. `MEMORY_BACKUP_OK|usage=37%`)
- Must handle all data writes itself (no agent loop, no tool calls — it's a standalone script)
- Use `json.dumps(..., ensure_ascii=False)` for Korean/unicode text in JSON files

### Memory File Format for Direct Script Access

| Property | Detail |
|----------|--------|
| Entry delimiter | `\n§\n` |
| MEMORY.md char limit | 2,200 (no profile) |
| USER.md char limit | 1,375 (no profile) |
| Profile path | `~/.hermes/profiles/<name>/memories/<FILE>.md` |
| Base path | `~/.hermes/memories/<FILE>.md` |

Use `content.count("§")` to count entries. Use `len(content)` for char usage (Python Unicode code points, matches `MemoryStore._char_count()`). Content is plain .md text — no special encoding.

**⚠️ Pitfall — `wc -c` != `len()` for non-ASCII:** When verifying from a shell, use `wc -m` (character count, POSIX) or `python3 -c "print(len(open('FILE').read()))"` instead of `wc -c`. The byte count (`wc -c`) overcounts Korean, Japanese, emoji, and other multi-byte UTF-8 characters. A 1,375-char Korean user profile would show as ~4,125 bytes with `wc -c`, falsely suggesting the limit is exceeded. Use `wc -m` or `len()` for MemoryStore-accurate character counts.

### Pitfalls

- **no_agent cron job script path MUST be relative** — the `cronjob()` tool rejects absolute paths for `script` when `no_agent=True`. Use just the filename if the script is in `~/.hermes/scripts/`.
- **Memory files may not exist yet** on a fresh install — handle `FileNotFoundError` gracefully.
- **Profile paths differ from base paths** — a cron job started before a profile switch may point at the wrong directory. Pin the profile in the cron job if needed.
- **⬆️ CRITICAL: Scripts that hardcode a profile path read WRONG data when the active session uses the base path** — The reverse direction is equally dangerous. If a backup/monitoring script hardcodes `~/.hermes/profiles/agent-1/memories/` but the active Hermes session runs in default mode (no profile), the script silently reads and reports stale/irrelevant data. This causes:
  - Dashboard stats showing incorrect usage percentages (e.g., showing 6% when real memory is at 30%)
  - Memory backups capturing agent-1's profile memory instead of the live base memory
  - A cron purge on the profile path leaving the actual base-path memory untouched — the core rule gets enforced on the wrong file
  - False confidence: "memory healthy at 6%" when the real memory file has 3 entries at 27% usage including stale server details
  
  **Fix:** NEVER hardcode a profile path in cron scripts. Always determine the active memory directory at runtime:
  ```python
  from pathlib import Path
  # Option A: Use the base path (safe when no profile is active)
  MEM_DIR = Path.home() / ".hermes" / "memories"
  
  # Option B: Check for active profile and resolve dynamically
  active_profile_file = Path.home() / ".hermes" / "active_profile"
  if active_profile_file.exists():
      profile = active_profile_file.read_text().strip()
      if profile and profile != "default":
          MEM_DIR = Path.home() / ".hermes" / "profiles" / profile / "memories"
      else:
          MEM_DIR = Path.home() / ".hermes" / "memories"
  else:
      MEM_DIR = Path.home() / ".hermes" / "memories"
  ```
  
  **Verification:** After a memory purge, always verify the correct file was modified by reading the base-path MEMORY.md (`~/.hermes/memories/MEMORY.md`) directly, not just the profile-specific one. Compare content lengths: a successful purge leaves ~130 bytes at the base path.
- **Races with the memory tool**: If an interactive session writes memory at the same time a cron backup script reads it, the read may get stale data or partial content. This is typically harmless for dashboard display purposes.
- **After purge, verify the RIGHT file was modified** — A cron job that does `write_file` on a profile-scoped path while the real MemoryStore serves from the base path creates the illusion of a clean purge without actually cleaning anything. The base-path file will still hold pre-purge entries. Always verify by reading back the base-path file after a maintenance cycle. The base path is `~/.hermes/memories/MEMORY.md` (no profile context) or `get_hermes_home() / "memories"`.