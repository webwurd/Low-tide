extends Node
## Runs the daily structure: Morning rituals -> Expedition -> Evening.
## Pure state + rules; Main performs the travel/fades/lighting.

enum Phase { MORNING, EXPEDITION, EVENING }

signal phase_changed(phase: int)
signal ritual_done(id: String)
signal day_started(day: int)
signal week_ended

const FIRST_FOUR := ["stove", "weights", "barometer", "tide_table"]
const RITUALS := ["stove", "weights", "barometer", "tide_table", "checkin"]
## How each morning job is worded, in one place (list, prompts and toasts all use it).
## `ORDER` is the order Arthur would naturally do them; `PHRASE` reads mid-sentence;
## `WHERE` says where it is (shown on Day 1).
const ORDER := ["stove", "barometer", "tide_table", "weights", "checkin"]
const PHRASE := {
	"stove": "make the coffee", "barometer": "check the barometer", "tide_table": "read the tide table",
	"weights": "wind the weights in the lighthouse", "checkin": "radio Clara",
}
const WHERE := {
	"stove": "the stove, in the cottage", "barometer": "on the cottage wall", "tide_table": "on the cottage wall",
	"weights": "in the lighthouse tower, up the path", "checkin": "the radio, on the desk",
}
const DUSK_MINUTE := 990.0          # 16:30 Clara nudges
const FORCED_HOME_MINUTE := 1260.0  # 21:00 Arthur heads in on his own

var phase := Phase.MORNING
var rituals: Dictionary = {}
var weights_wound := false
var lamp_lit := false
var log_written := false
var evening_call_done := false
var dusk_nudged := false

func data() -> DayData:
	return Days.get_day(GameClock.day)

func begin_day(day: int) -> void:
	GameClock.set_time(day, Days.WAKE_MINUTE)
	rituals.clear()
	weights_wound = false
	lamp_lit = false
	log_written = false
	evening_call_done = false
	dusk_nudged = false
	_set_phase(Phase.MORNING)
	day_started.emit(day)

func _set_phase(p: int) -> void:
	phase = p
	phase_changed.emit(p)

func complete_ritual(id: String) -> void:
	if rituals.has(id):
		return
	rituals[id] = true
	if id == "weights":
		weights_wound = true
	ritual_done.emit(id)

func ritual_count() -> int:
	return rituals.size()

func can_check_in() -> bool:
	for r in FIRST_FOUR:
		if not rituals.has(r):
			return false
	return true

func morning_complete() -> bool:
	return rituals.size() >= RITUALS.size()

## The jobs among `ids` that are not done yet, in the natural order.
func remaining(ids: Array = RITUALS) -> Array:
	var out: Array = []
	for r in ORDER:
		if ids.has(r) and not rituals.has(r):
			out.append(r)
	return out

## "read the tide table and wind the weights in the lighthouse"
static func join_phrases(list: Array) -> String:
	var parts: Array = []
	for id in list:
		parts.append(String(PHRASE.get(id, id)))
	if parts.size() <= 1:
		return "".join(parts)
	return ", ".join(parts.slice(0, parts.size() - 1)) + " and " + parts[parts.size() - 1]

## "Still to do: ..." for a refusal, or "" when nothing is left among `ids`.
func still_to_do(ids: Array = RITUALS) -> String:
	var left := remaining(ids)
	return "" if left.is_empty() else "Still to do: %s." % join_phrases(left)

## Day 1's opening instruction.
func opening_line() -> String:
	var steps: Array = []
	for id in ORDER.slice(0, ORDER.size() - 1):
		steps.append(String(PHRASE[id]))
	return "Start the day: %s, then %s." % [", ".join(steps), PHRASE["checkin"]]

func step_outside() -> void:
	if phase == Phase.MORNING:
		_set_phase(Phase.EXPEDITION)

func lamp_ready() -> bool:
	return GameClock.minute_of_day >= data().lamp_after

func light_lamp() -> void:
	lamp_lit = true
	_set_phase(Phase.EVENING)

func force_evening() -> void:
	if phase != Phase.EVENING:
		_set_phase(Phase.EVENING)

func write_log() -> void:
	if log_written:
		return
	log_written = true
	GameState.add_log(GameClock.day, LogEntries.compose(GameClock.day))

func start_evening_call() -> void:
	evening_call_done = true

## The last evening is not over until Arthur has made his choice.
func ending_chosen() -> bool:
	return GameState.has_flag("ending_a") or GameState.has_flag("ending_b") or GameState.has_flag("ending_c")

func final_pending() -> bool:
	return GameClock.day >= Days.LAST_DAY and not ending_chosen()

func can_sleep() -> bool:
	if final_pending():
		return false
	return lamp_lit and log_written and evening_call_done

func sleep_blockers() -> String:
	if not lamp_lit: return "The lamp isn't lit yet."
	if not log_written: return "I haven't written up the log."
	if not evening_call_done: return "I should call Clara before turning in."
	if final_pending(): return "I haven't decided what to do about the tapes."
	return ""

## Ends the day. Returns false when the final day has been completed.
func sleep() -> bool:
	if GameClock.day >= Days.LAST_DAY:
		week_ended.emit()
		return false
	begin_day(GameClock.day + 1)
	return true

func to_dict() -> Dictionary:
	return {"phase": phase, "rituals": rituals, "weights_wound": weights_wound, "lamp_lit": lamp_lit,
		"log_written": log_written, "evening_call_done": evening_call_done, "dusk_nudged": dusk_nudged}

func from_dict(d: Dictionary) -> void:
	phase = int(d.get("phase", 0))
	rituals = d.get("rituals", {})
	weights_wound = d.get("weights_wound", false)
	lamp_lit = d.get("lamp_lit", false)
	log_written = d.get("log_written", false)
	evening_call_done = d.get("evening_call_done", false)
	dusk_nudged = d.get("dusk_nudged", false)
