"""The breakdancer's routine for this video (the figure is motionkit.dancer), bar by bar
against the song (96 BPM, a bar is 2.5 s). Between the tricks he just bounces in place,
arms swinging loosely from side to side."""
from motionkit.dancer import (Routine, backspin, bounce, cart, crouch, footwork, freeze, headspin, stance,
                              tada, windmill)


def routine(music, spots):
    B = music.BEAT
    at = dict(music.CARDS)
    drop = music.TIMES["drop"]
    roll0, reveal = music.TIMES["reveal_roll"]
    counted = music.TIMES["count"][1]
    last = music.END - music.BAR                 # the final bar: drums stop, then one last hit
    hit = last + 2 * B
    r = Routine(B, spots)

    x, y = spots["intro"]
    r.jump(drop - 0.88, drop, (x, -10.8), "intro")             # leaps up from below onto the drop
    r.move(drop, at["hours"] - B - 0.13, bounce, 0.25)
    r.leave(at["hours"], "intro", "hours")                     # each card: a leap through the wipe
    r.move(at["hours"], counted, bounce, 0.25)
    r.move(counted, at["crew"] - B - 0.13, footwork, 0.3)      # down to the floor as the count lands
    r.leave(at["crew"], "hours", "crew")
    r.move(at["crew"], at["crew"] + 2.5, bounce, 0.25)
    r.move(at["crew"] + 2.5, at["crew"] + 3.75, backspin, 0.3)
    r.move(at["crew"] + 3.75, at["reactions"] - B - 0.13, bounce, 0.3)
    r.leave(at["reactions"], "crew", "reactions")
    r.move(at["reactions"], at["reactions"] + 2.5, bounce, 0.25)
    r.move(at["reactions"] + 2.5, at["reactions"] + 5.0, footwork, 0.3)
    r.move(at["reactions"] + 5.0, at["reactions"] + 6.15, bounce, 0.3)
    r.move(at["reactions"] + 6.15, at["venues"] - B - 0.13, stance, 0.1)   # the break: drums stop
    r.leave(at["venues"], "reactions", "venues")
    r.move(at["venues"], at["venues"] + 1.25, backspin, 0.25)  # straight into a spin on the impact
    r.move(at["venues"] + 1.25, at["venues"] + 5.0, bounce, 0.3)
    r.move(at["venues"] + 5.0, at["song"] - B - 0.13, footwork, 0.3)
    r.leave(at["song"], "venues", "song")
    # the hat trick: into a headspin as the drumroll starts, the hat flies off, and it lands
    # back on his head on the reveal
    r.move(at["song"], roll0, bounce, 0.25)
    r.hold(roll0 - 0.1, roll0 + 0.08, cart(1), 0.16)
    r.move(roll0 + 0.08, reveal - 0.42, headspin, 0.16)
    r.hold(reveal - 0.42, reveal - 0.24, cart(-1), 0.16)
    r.hold(reveal - 0.24, reveal - 0.06, crouch(0.5), 0.16)
    r.move(reveal - 0.06, reveal + 0.55, tada, 0.08)
    r.move(reveal + 0.55, at["summary"] - B - 0.13, bounce, 0.3)
    r.hat_trick(roll0 + 0.06, reveal)
    r.leave(at["summary"], "song", "summary")
    r.move(at["summary"], at["summary"] + 3 * B, windmill, 0.3)
    r.move(at["summary"] + 3 * B, at["summary"] + 5.0, bounce, 0.3)
    r.move(at["summary"] + 5.0, at["teaser"] - B - 0.13, footwork, 0.3)
    r.leave(at["teaser"], "summary", "teaser")
    r.move(at["teaser"], at["teaser"] + 2.5, bounce, 0.25)
    r.move(at["teaser"] + 2.5, at["teaser"] + 2.5 + 3 * B, windmill, 0.3)
    r.move(at["teaser"] + 2.5 + 3 * B, last, bounce, 0.3)
    r.move(last, hit - 0.1, footwork, 0.3)
    r.move(hit - 0.1, music.END + 1.0, freeze, 0.1)           # and freeze on the last hit
    return r
