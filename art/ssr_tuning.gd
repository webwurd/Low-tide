class_name SsrTuning
## Screen-space reflection settings for the effect tiers (SkyRig.tier(): 0 Low / Steam Deck, 1 Medium, 2 High).
## Medium and High only, behind the "reflections" Setting. Short rays, soft fades at the screen edges and a
## shallow depth tolerance keep it cheap and keep the matte painterly surfaces from mirroring.

static func apply(e: Environment, tier: int, enabled: bool) -> void:
	e.ssr_enabled = enabled and tier >= 1
	e.ssr_max_steps = 64 if tier >= 2 else 40
	e.ssr_fade_in = 0.15
	e.ssr_fade_out = 2.0
	e.ssr_depth_tolerance = 0.3
