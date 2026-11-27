# Football Player Rating V3

The Player Card no longer uses `player_id` in any rating formula.

## Data sources

1. Physical profile: height, weight, shoulder width, leg length, body type.
2. Basic match statistics: matches, goals, assists, yellow cards, minutes.
3. Optional advanced metrics: top speed, sprints/90, shot accuracy, pass accuracy, dribble success, tackles/90, interceptions/90, duel win %.

If advanced metrics are missing, the application does not invent them. The corresponding attribute is shown as ESTIMATED or HYBRID and a confidence percentage is displayed.

## Attribute logic

- PAC: top speed + sprints/90 + body speed potential. Without measured speed, body proportions are used as an estimate.
- SHO: goals/90 + shot accuracy when available + a small physical-power component.
- PAS: assists/90 + pass accuracy when available.
- DRI: dribble success when available + agility potential from body proportions.
- DEF: tackles + interceptions + duel win % + discipline + physical strength. Without defensive data it remains an estimate.
- PHY: physical strength from weight/shoulders/height + duel win % + playing-time availability.

## OVR

OVR is a weighted average of PAC/SHO/PAS/DRI/DEF/PHY. Weights depend on position:

- Forward: SHO and DRI have the largest weights.
- Midfielder: PAS and DRI have the largest weights.
- Defender: DEF and PHY have the largest weights.
- Goalkeeper: DEF and PHY have the largest weights in this simplified project model.

## 3D model

The mannequin is parametric. Height changes total model height, leg length changes hip/knee proportions, shoulder width changes torso width, weight/BMI changes body depth and limb thickness, and body type changes the overall build.
