# Team Impact Scoring

Team Impact ranks the five players on the selected player's team:

```text
MVP
2nd
3rd
4th
TROLL XD
```

`TROLL XD` is the playful label for the lowest per-match Impact Score.

## Role weights

| Role | KP | Damage | Gold | Vision | CS | Objective participation | Team objectives secured | Utility | Survival |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Top | 25% | 25% | 10% | 10% | 10% | 15% | 0% | 0% | 5% |
| Jungle | 25% | 20% | 10% | 15% | 5% | 15% | 5% | 0% | 5% |
| Mid | 25% | 25% | 10% | 10% | 10% | 15% | 0% | 0% | 5% |
| ADC | 25% | 30% | 10% | 5% | 10% | 15% | 0% | 0% | 5% |
| Support | 30% | 5% | 5% | 30% | 0% | 15% | 0% | 10% | 5% |

## Metrics

- Kill participation uses kills plus assists divided by team kills.
- Damage, gold, vision, and objective participation are normalized against
  the selected team and documented role expectations.
- Vision score includes placed wards, destroyed wards, control wards, and
  vision duration. Wards are not scored a second time.
- Support utility is 10% of the total score: 5% healing plus shielding and 5%
  crowd-control time.
- Missing metrics are removed and remaining weights are renormalized.
- Survival accounts for deaths relative to team deaths.

## Timeline objectives

Match Timeline credits both the killer and assisting participants for:

- Baron,
- Dragons and Elder Dragons,
- Rift Herald,
- Void Grubs,
- Atakhan,
- towers,
- inhibitors.

Jungle has a separate 5% Team objectives secured component. It counts each
Baron, Dragon, Elder/Soul Dragon, Rift Herald, Void Grub, and Atakhan secured by
the team regardless of which teammate landed the final hit. Structures are not
included in this count; they remain part of general objective participation.

Riot Match-V5 does not expose the client's post-game letter grade (`S+`, `A-`,
and similar). The API returns `riotGrade: null`.
