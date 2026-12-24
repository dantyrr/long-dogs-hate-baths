# Long Dogs Hate Baths

A pass-the-phone game for two kids. Everybody hides their very long dogs under the leaves. Then you take turns throwing water balloons at the other yard, and any dog you find goes in the bath.

It is a plain web page: no build step, no server code, no accounts, no ads. It runs in any phone browser and can be added to the home screen, where it opens full screen. The first visit saves the whole game, so it works offline after that.

## Play it

```
npm start        # then open http://localhost:8080
npm test         # rules, full random games, and the offline file list
```

To put it online with GitHub Pages: **Settings > Pages > Deploy from a branch**, pick `main` and `/ (root)`.

## How a game goes

1. **Hide.** Each player drags their dogs around the yard, taps a dog to turn it, then covers them with leaves and passes the phone.
2. **Throw.** You get 3 water balloons a turn, and every throw uses one up. If you hit a dog, you see which part you hit (nose, tummy or butt), which is a clue to where the rest is.
3. **Tricks.** Once a game each, for free: the sprinkler soaks a plus of 5 squares, and the squeaky carrot makes every dog hiding in a 3 by 3 patch bark.
4. **Bath time.** Find every dog in the other yard to win. If the player who went first finishes first, the other player gets one last turn, so going first is not an advantage.

The small yard (6 by 6, 3 dogs) is about 7 turns each. The big yard (8 by 8, 5 dogs) is about 12.

Only the hiding step is secret. While throwing, the screen shows nothing the other player can't see, so the phone can also sit on the table between you. The game in progress, names and wins are saved on the phone.

## Changing things

| What | Where |
| --- | --- |
| Dogs, yard sizes, balloons per turn | top of `js/rules.js` |
| What the game says | top of `js/main.js` |
| Sounds and music (all made in code) | `js/audio.js` |
| Files saved for offline play | `FILES` in `sw.js` (`npm test` fails if one is missing) |

## The art

The dogs are 3D models with real fur and knitted sweaters, built in Python and path-traced with Blender's Cycles renderer. The scripts are in `art/`; the finished pictures are in `assets/`.

```
python3.13 -m venv venv && venv/bin/pip install bpy==5.2.6 pillow scikit-image
cd art
python sprites.py out/dogs limo:h:hide limo:v:caught bean:h:bath ...
python props.py   out/props pile:orange:0 find:gnome tool:carrot nopeek:limo bath ...
LOGO_FONT=TitanOne.ttf python scenes.py out/props title lawn logo icon
python pack.py out/dogs out/props ../assets
```

Fonts: Fredoka (menus) and Titan One (logo), both under the SIL Open Font License.
