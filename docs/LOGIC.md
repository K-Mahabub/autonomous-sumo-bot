============================================================================
 AUTONOMOUS SUMOBOT - PURPOSE AND LOGIC
============================================================================

PURPOSE
----------------------------------------------------------------------------
This is a fully autonomous robot built to compete in a Robo-Sumo match.
The goal of the game is simple: two robots are placed inside a circular ring
and each tries to push the other one out across the white border line. A bot
loses the moment any part of it crosses that border.

So the bot has two jobs that it must balance at every instant:
  1. Stay inside the ring (never drive itself off the edge).
  2. Find the opponent and push it out of the ring.

The bot receives no remote control of any kind. Once it is started it must
sense the world and decide everything on its own for the rest of the match.


HOW THE LOGIC WORKS
----------------------------------------------------------------------------
The bot's behavior is built on a strict PRIORITY SYSTEM. On every cycle of
its decision loop it checks a list of situations from most important to least
important. The first situation that matches wins, the bot acts on it, and the
rest of the list is ignored for that cycle. This guarantees that survival
always beats aggression.

The priority order, from highest to lowest, is:

    1. EDGE AVOIDANCE   (don't fall out)
    2. ATTACK           (charge the opponent)
    3. SEARCH           (look for the opponent)


PRIORITY 1 - EDGE AVOIDANCE
----------------------------------------------------------------------------
This is the single most important behavior and it is always checked first.

The bot looks at the ground near its front corners to tell whether it is
about to roll over the white boundary line. The dark playing surface and the
bright white border reflect very differently, so the bot can tell "I am still
on safe ground" from "I am at the edge."

Depending on which side detects the edge, the bot reacts:

  - Edge seen on BOTH corners -> it is heading straight at the border.
        The bot backs up, then spins roughly half a turn so it is now
        facing back toward the center of the ring.

  - Edge seen on the LEFT corner only -> back up, then turn away to the
        right and continue.

  - Edge seen on the RIGHT corner only -> back up, then turn away to the
        left and continue.

In every edge case the rule is the same: get away from the border first,
re-aim toward the inside, and only then go back to thinking about attacking.
Because this check runs before anything else, the bot will abandon a charge
mid-attack if continuing would carry it off the ring.


PRIORITY 2 - ATTACK
----------------------------------------------------------------------------
If the bot is not in danger of falling out, it looks ahead to see if an
opponent is in range. It watches three directions: front-left, front-center,
and front-right. If something is detected close enough in any of those
directions, the bot switches into attack mode.

The bot then aims for the opponent based on where it was spotted:

  - Opponent dead ahead (center) -> drive straight forward at full power to
        ram and push.

  - Opponent off to the left -> pivot toward the left while moving, steering
        the nose onto the target so the next moment it can drive straight in.

  - Opponent off to the right -> pivot toward the right in the same way.

When more than one direction sees the opponent, the bot favors the closest
target, and prefers a straight-ahead charge whenever the center is the
nearest, because pushing head-on delivers the most force.

The intent is always the same: line the opponent up directly in front and
then drive into it hard enough to shove it over the border.


PRIORITY 3 - SEARCH
----------------------------------------------------------------------------
If the bot is safe from the edge AND cannot see an opponent anywhere, it
assumes the opponent is somewhere it isn't currently looking. So it simply
rotates in place, sweeping its sensors around the ring, until a target comes
into view. The instant something is detected, the ATTACK behavior takes over
on the next cycle.

This means an idle bot is never truly idle - it is constantly turning and
scanning so it can find and engage the opponent as quickly as possible.


THE MATCH FLOW, IN PLAIN TERMS
----------------------------------------------------------------------------
1. The match begins. By the rules the bot must wait a short fixed delay
   before it is allowed to move, so it holds still during that countdown.

2. After the delay it enters its main loop and repeats forever:
        "Am I about to fall off? -> if yes, escape the edge."
        "Do I see the opponent?  -> if yes, charge and push it out."
        "See nothing?            -> spin and search until I do."

3. It keeps cycling through that list many times per second, so its reactions
   feel instant and it can flip between escaping, attacking, and searching
   smoothly as the situation around it changes.

The whole strategy can be summed up in one sentence: never leave the ring,
push the opponent out whenever you can see it, and keep turning to look for
it whenever you can't.
============================================================================
