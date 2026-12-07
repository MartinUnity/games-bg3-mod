# Item coverage (tools/item_coverage.py)

```
== CLASS COVERAGE ==  (items boosting each ability, by band)
Barbarian  (str:primary, con:secondary)  usable families: 60
    primary   str: +0: as=8   +1: ws=8 as=1   +2: ws=7 as=2   +3: ws=7 as=2   +4: as=3   +6: as=1   +7: as=1   +12: as=1
    secondary con: +0: as=16   +1: ws=17 as=13   +2: ws=16 as=1   +3: ws=17 as=9   +4: as=10   +5: ws=1   +6: as=1   +7: as=1   +12: as=1

Bard  (cha:primary, dex:secondary)  usable families: 39
    primary   cha: +0: as=8   +6: as=1
    secondary dex: +0: as=13   +1: ws=4   +2: ws=4 as=4   +3: ws=4 as=4   +4: as=4   +6: as=1

Cleric  (wis:primary, con:secondary)  usable families: 43
    primary   wis: +0: as=16   +1: ws=3 as=1   +2: ws=3 as=2   +3: ws=3 as=3   +4: as=4   +6: as=1   +12: as=1
    secondary con: +0: as=16   +1: ws=8 as=13   +2: ws=7 as=1   +3: ws=7 as=9   +4: as=10   +6: as=1   +7: as=1   +12: as=1

Druid  (wis:primary, con:secondary)  usable families: 36
    primary   wis: +0: as=16   +1: ws=2 as=1   +2: ws=2 as=2   +3: ws=2 as=3   +4: as=4   +6: as=1   +12: as=1
    secondary con: +0: as=16   +1: ws=7 as=13   +2: ws=6 as=1   +3: ws=6 as=9   +4: as=10   +6: as=1   +7: as=1   +12: as=1

Fighter  (str:primary, con:secondary)  usable families: 64
    primary   str: +0: as=8   +1: ws=8 as=2   +2: ws=7 as=4   +3: ws=7 as=4   +4: as=5   +6: as=1   +7: as=1   +12: as=2
    secondary con: +0: as=16   +1: ws=17 as=17   +2: ws=16 as=4   +3: ws=17 as=15   +4: as=14   +5: ws=1 as=2   +6: as=1   +7: as=1   +12: as=2

Monk  (dex:primary, wis:secondary)  usable families: 33
    primary   dex: +0: as=13   +1: ws=3   +2: ws=3   +3: ws=3
    secondary wis: +0: as=15   +1: ws=2   +2: ws=2   +3: ws=2

Paladin  (str:primary, cha:secondary, con:tertiary)  usable families: 64
    primary   str: +0: as=8   +1: ws=8 as=2   +2: ws=7 as=4   +3: ws=7 as=4   +4: as=5   +6: as=1   +7: as=1   +12: as=2
    secondary cha: +0: as=9   +1: ws=1 as=1   +2: ws=1 as=1   +3: ws=1 as=1   +4: as=1   +5: as=1   +6: as=1   +12: as=2
    tertiary  con: +0: as=16   +1: ws=17 as=17   +2: ws=16 as=4   +3: ws=17 as=15   +4: as=14   +5: ws=1 as=2   +6: as=1   +7: as=1   +12: as=2

Ranger  (dex:primary, wis:secondary)  usable families: 60
    primary   dex: +0: as=13   +1: ws=6   +2: ws=6 as=4   +3: ws=6 as=4   +4: as=5   +5: ws=1   +6: as=1   +12: as=1
    secondary wis: +0: as=16   +1: ws=3 as=1   +2: ws=4 as=2   +3: ws=3 as=3   +4: as=4   +6: as=1   +12: as=1

Rogue  (dex:primary, con:secondary, int:tertiary)  usable families: 39
    primary   dex: +0: as=13   +1: ws=4   +2: ws=4 as=4   +3: ws=4 as=4   +4: as=4   +6: as=1
    secondary con: +0: as=12   +1: ws=11 as=4   +2: ws=8   +3: ws=9 as=4   +4: as=4   +6: as=1
    tertiary  int: +0: as=9   +6: as=1

Sorcerer  (cha:primary, con:secondary)  usable families: 22
    primary   cha: +0: as=8
    secondary con: +0: as=12   +1: ws=2   +2: ws=2   +3: ws=2

Warlock  (cha:primary, con:secondary)  usable families: 35
    primary   cha: +0: as=8   +6: as=1
    secondary con: +0: as=12   +1: ws=7 as=4   +2: ws=5   +3: ws=5 as=4   +4: as=4   +6: as=1

Wizard  (int:primary, con:secondary)  usable families: 22
    primary   int: +0: as=9
    secondary con: +0: as=12   +1: ws=2   +2: ws=2   +3: ws=2

== GAPS / CANDIDATES ==  (Con is the deliberate generic filler)
Bard      primary   cha WEAPON: nothing at +1..+3.
            extend our ladder: WPN_Dagger, WPN_Greatclub, WPN_HandCrossbow, WPN_Longsword, WPN_Mace, WPN_Quarterstaff, WPN_Shortsword, WPN_Spear
            vanilla +1/+2 only, no ladder of ours: WPN_Club, WPN_Dart, WPN_Handaxe, WPN_Javelin, WPN_LightCrossbow, WPN_LightHammer, WPN_Rapier, WPN_Shortbow, WPN_Sickle
Rogue     tertiary  int WEAPON: nothing at +1..+3.
            extend our ladder: WPN_Dagger, WPN_Greatclub, WPN_HandCrossbow, WPN_Longsword, WPN_Mace, WPN_Quarterstaff, WPN_Shortsword, WPN_Spear
            vanilla +1/+2 only, no ladder of ours: WPN_Club, WPN_Dart, WPN_Handaxe, WPN_Javelin, WPN_LightCrossbow, WPN_LightHammer, WPN_Rapier, WPN_Shortbow, WPN_Sickle
Sorcerer  primary   cha WEAPON: nothing at +1..+3.
            extend our ladder: WPN_Dagger, WPN_Quarterstaff
            vanilla +1/+2 only, no ladder of ours: WPN_LightCrossbow
Warlock   primary   cha WEAPON: nothing at +1..+3.
            extend our ladder: WPN_Dagger, WPN_Greatclub, WPN_Mace, WPN_Quarterstaff, WPN_Spear
            vanilla +1/+2 only, no ladder of ours: WPN_Club, WPN_Dart, WPN_Handaxe, WPN_Javelin, WPN_LightCrossbow, WPN_LightHammer, WPN_Shortbow, WPN_Sickle
Wizard    primary   int WEAPON: nothing at +1..+3.
            extend our ladder: WPN_Dagger, WPN_Quarterstaff
            vanilla +1/+2 only, no ladder of ours: WPN_LightCrossbow
```
