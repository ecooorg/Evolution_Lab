from aether.storage.schemas import Signal


def salience(signal):
    return 0.45*signal.urgency + 0.30*signal.novelty + 0.25*signal.drive_alignment


def compete(candidates, capacity=3):
    for item in candidates:
        item.salience = salience(item)*item.decay
    winners = sorted(candidates,key=lambda item:item.salience,reverse=True)[:max(1,capacity)]
    winner_ids = {id(item) for item in winners}
    for item in candidates:
        if id(item) not in winner_ids:
            item.decay *= 0.8
    return winners


def generate_codelets(stimulus="", owner_message=False, drives=None, reverse_status=None):
    drives, status = drives or {}, reverse_status or {}
    candidates = [
        Signal(source="OwnerCodelet",content=stimulus or "No owner message",urgency=1.0 if owner_message else .1,
               novelty=1.0 if owner_message else .2,drive_alignment=1.0 if owner_message else .2),
        Signal(source="HomeostasisCodelet",content="Review drive imbalance",urgency=.55,novelty=.5,
               drive_alignment=1-float(drives.get("coherence",.5))),
        Signal(source="ReverseAnomalyCodelet",content=str(status),urgency=.7 if status.get("status")=="failed" else .25,
               novelty=.7,drive_alignment=1-float(drives.get("efficiency",.5))),
        Signal(source="CuriosityCodelet",content="Inspect unknown Reverse modules",urgency=.35,novelty=.8,
               drive_alignment=float(drives.get("curiosity",.5)))
    ]
    return compete(candidates,3)
