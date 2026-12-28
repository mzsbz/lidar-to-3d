# Design: look

How the rebuilt church looks: its materials, the worn condition of its walls, the light and the cameras. Settled with the user on 2026-12-26. How the code does it belongs to the changes that build it. The structure is in [map.md](../../../architecture/church-rebuild.md).

It rests on quick studies: the rough church in plain colours with the trial tower on both sides, in three kinds of light and from six cameras, and one piece of the right nave wall, about 5 by 4.6 m, copied in a new material. They are in `out/look-sitting/` on the user's computer, which Git ignores.

## Materials

1. **White, blue, cream and red plaster**
2. **Grey repair mortar**
3. **Weathered cement and stone**, for ledges, low walls, the platform and the steps, and sandstone for the frame and sill of the main door
4. **Roof tiles**
5. **Painted wood and painted metal**
6. **Bare metal**, including the bells
7. **Glass**, clear and coloured
8. **Ground:** asphalt, earth and grass

They belong to the kit, and every region takes them from there. On 2026-12-28 the paving of small set stones came to them, because the forecourt is no asphalt.

**Colours come from places in the scan without glare and shadow**, and are judged in the neutral light. The scan's colours are not true: sunlit walls are burnt out to white, and shaded ones have a blue cast.

## The worn condition

1. **Each repair, large stain, crack and piece of writing is copied where it is.** Its outline is traced from the scan and filled with new material.
2. **An outline is a list of measured points**, like every other size of the church. No part of the scan's picture is stored or used, so decision 8 of the map holds.
3. **A program may propose outlines, and the modeller decides.** In the study it found most repairs, but missed several large ones and took some shadows for repairs. Each outline is looked at beside the scan.
4. **Light in the scan is not condition.** Shadows, glare, leaves and pictures of people are not copied. A mark is copied only if it cannot be one of those. In doubt it is not copied as something that it may not be: `modeller` decides, records it as *partly seen* or *invented* or leaves it out, and lists it in the report. (Changed on 2026-12-26: before, the user decided in doubt.)
5. **Fine grain, small dirt and the frayed edge of a repair are invented.** They are too small for the scan. Larger marks are never invented where the scan shows the wall: the first study had random cracks, which was wrong.
6. **Repairs differ from each other** in tone, roughness and edge, and the wall between them has many tones. The study failed here: its repairs were too even, its edges too clean, and its wall had too few colours.

## What the scan does not show

- **The left wall of the nave** is hidden in large parts by glare and by shadows of leaves. What can be seen is copied. The rest is invented in the manner of the right wall and marked *invented*.
- The same holds for any other wall behind leaves or in glare.

## The main door

It is closed and white, with two leaves that are alike. The scan shows them swung inwards. The left one is seen from top to bottom, the right one only in part.

| On each leaf | Heights above the forecourt |
| --- | --- |
| The leaf, about 1.33 m wide with its strip | 1.15 to 4.86 m |
| Upper panel | 2.72 to 4.66 m |
| Tall diamond of thin raised strips in it, about 75 cm wide | 2.80 to 4.58 m |
| Lower panel, below a plain crossbar | 1.56 to 2.43 m |
| Small diamond in it, about as wide | 1.62 to 2.385 m |
| Plain board at the foot | up to 1.37 m |

A narrow raised strip runs along the free edge from top to bottom. The leaves are grey-brown in the scan because they stand in the shade; the white comes from the user. The dark red wood behind the opening belongs to an inner frame 2.4 m further in and is not built.

**2026-12-27: the leaf is wider than written here before.** It said about 1.2 m. With the thick strip on its free edge the left leaf measures 1.33 m, and two of them fill the opening of 2.65 m. The numbers to build from are in entry 13 of the parts list, which differ from the table by up to 6 cm at the foot and 4 cm in the width of the diamonds.

**The parts list was wrong here.** Entry 13 called the leaves *invented*. The change that built the kit corrected it to *partly seen*.

## Light

- **Late afternoon** for the film pictures: a low, warm sun, 13 degrees high in the study. It comes from the front right, where it grazes the front, so that ledges and rough plaster show, and lights the right side fully. Since 2026-12-29 it stands elsewhere in the four pictures of the left side, the back and from the air, see [the final look](#the-final-look).
- **Overcast** for judging colours, because the warm sun tints everything orange.

Midday, which is nearest to the scan, was the third choice. It is flatter and lost.

## Cameras

| Picture | Stands at | Looks at | Lens |
| --- | --- | --- | --- |
| 1. Main shot: front and right side | 29, -31, 1.5 | 1, 5, 12.8 | 25 mm |
| 2. Straight on | 0, -70, 4 | 0, 0, 13 | 50 mm |
| 3. Right side with the patched wall | 26, 34, 2.8 | 9.5, 13, 7 | 24 mm |
| 4. Door and steps | 3.8, -12.5, 1.2 | -0.4, 0, 4.4 | 23 mm |
| 5. Belfry | -4, -19, 19 | -9.3, 2, 17.5 | 52 mm |
| 6. From the air | -34, -36, 32 | 0, 17, 7 | 32 mm |

Places are in metres of the church frame, lenses for a sensor 36 mm wide, and pictures are 16 to 9. The six cameras are fixed, their framing is not.

**2026-12-26: pictures 1, 2 and 4 are framed anew**, from the same places. The right spire was cut off in picture 1, which looked at 1, 5, 11.2 with 28 mm, and the lower steps in picture 4, which looked at -0.4, 0, 5 with 28 mm. Picture 2 had 52 mm and little room above the spires. Now the front is whole in 1 and 2, from the lowest step to the tips of both towers, and in 4 from the lowest step to the tops of the front windows. A test holds this.

**Pictures 4 and 5 are the closest, so they decide how fine the detail has to be.** Things that no picture shows closely may be simpler.

**2026-12-27: three more, for the left side and the back.** Traced through the rough church, the six showed the left wall of the nave at its best in 3.5 % of a picture, and the right side and the back of the rear wing nowhere in more than 0.3 %. So a fault there could not be judged in the light of the film. The six stay as they are.

| Picture | Stands at | Looks at | Lens | Shows |
| --- | --- | --- | --- | --- |
| 7. Left side, the mirror image of 3 | -26, 34, 2.8 | -9.5, 13, 7 | 24 mm | the left wall of the nave, 40 % of the picture |
| 8. Right rear corner | 27, 66, 5 | 3, 38, 8.6 | 32 mm | the rear wing, 27 %, with 66 pixels for each metre |
| 9. Left rear corner | -27, 64, 5 | -4, 38, 8.6 | 32 mm | the rear wing, 30 %, with 71 pixels for each metre |

A test holds that each long side fills a quarter of one picture and the rear wing a tenth of 8 and of 9.

**2026-12-29: pictures 8 and 9 got a longer lens**, from the same places. They looked at 2, 41, 7 and -3, 41, 7 with 28 mm, and the rear wing filled 21 % and 23 %.

These pictures are for judging the look. The cameras that compare the church with the scan stay as they are.

## Order

**The kit proves the red wall first.** The same piece of the right wall is made again with the kit's material and shown beside the scan. No large wall is built before the user has accepted it.

**Accepted on 2026-12-26, in its second version.** Asked whether they accept this red wall as the way to build the large walls, including the colour matching and with the flaking area improved later, the user answered: "Yes let's move on". So these hold:

- **Colour matching:** soft spots of colour are placed by hand, and a script may measure how far each place is from the scan. No picture of the scan is used on a wall.
- **Large walls get fewer and larger spots.** The density of the sample, about 180 on 5 by 4.6 m, is only for places that a film camera sees closely.
- **The flaking area is improved with the right wall of the nave.** Its ledges look like crumpled paper from close up; the scan shows longer, slanting ones.
- **The late afternoon pictures are darker and richer in contrast than in the study,** because the first settings bleached the red. The sun has not changed.

## Played through

| Case | Result |
| --- | --- |
| A diagonal shadow lies across the right wall | Not copied. The repairs under it are |
| A repair goes on behind a window's balcony | Its outline is closed behind the balcony, where nobody sees it |
| A repair runs from the wall over the band at its foot | One outline for both, so that it does not break at the edge |
| The upper left wall is burnt out to white | Red plaster with invented repairs, marked *invented* |
| A dark spot may be a stain or a leaf's shadow | Not copied as something that it may not be. `modeller` decides, records it as *partly seen* or *invented* or leaves it out, and lists it in the report (changed on 2026-12-26) |
| Writing on a wall | Copied, as the parts list names it |
| The front looks orange in picture 1 | Judged in the overcast light before a colour is changed |

## The kit is approved

On 2026-12-26 the user saw the sheet of all samples and approved it, together with the changed entry 13 of the parts list. The day of the review was already that day. So these hold:

- **The spires are cream.** In the scan they are warmer than the white foot below them in the same sun.
- **The white stays as it is.** Its brightness is an estimate, because the sunlit white is burnt out in the scan. A photo of the front on a cloudy day would settle it.

And these are left to the regions:

- **The front in the late afternoon:** blue turns greyish purple and white turns beige. When the front stands, the user sees it in two or three warmths of light and chooses. Its smears run sideways in the scan; those of the sample ran down, until the front taught the kit to do both (2026-12-27).
- **The towers:** the crumbled lime on the edge of the cornices is built as real shape, and some panes of the round windows are light. (2026-12-27: the scan shows that the edges are whole. Only the thin white layer is gone in a few places, and that comes as paint. The panes are light.)
- **The rear wing:** the pale yellow patches at the foot of its right wall are marks and not a fifth colour of plaster.

## The warmth of the afternoon

**2026-12-27: three candidates, drawn on the finished front.** Only the temperature of the sun changes. Its direction, its strength and the sky stay. Values are red, green and blue of 255 in the picture *main*, for the front of the right tower, the front wall and the right wall of the nave. For this the towers and the nave, which are still rough shapes, had the kit's plasters on them.

| Sun | Blue plaster | White plaster | Red plaster |
| --- | --- | --- | --- |
| overcast, for comparison | 137, 143, 173 | 208, 206, 202 | 161, 120, 102 |
| 3700 K, recorded until 2026-12-28 | 115, 109, 125 | 184, 169, 158 | 196, 125, 86 |
| **4300 K, chosen** | 116, 116, 136 | 184, 175, 167 | 196, 132, 99 |
| 5000 K | 117, 122, 147 | 184, 179, 175 | 195, 139, 112 |

- **4300 K was the recommendation, and the user chose it.** At 3700 K the blue has only 10 more blue than red, against 36 in the overcast light, and it turns purple while the white turns beige. At 4300 K it is 20, and the white still looks like evening. At 5000 K it is 30, but then the white is almost as neutral as in the overcast light, and the picture loses the evening.
- **The red wall is not what decides.** It is deeper than in the overcast light in all three: red minus blue is 110, 97 and 83, against 59.
- **The front's own blue behaves the same.** On the fields under the large cornice, seen straight on, blue minus red is 7, 18 and 28, against 37.
- **The user chooses after the towers are built,** from the same pictures drawn again.

**2026-12-27: the same three, drawn again with finished towers.** Measured as before in *main*, with the kit's plasters on the nave and asphalt on the ground, which are still rough shapes. The blue is now that of the finished shaft of the right tower, beside its panel.

| Sun | Blue plaster | White plaster | Red plaster |
| --- | --- | --- | --- |
| overcast, for comparison | 134, 140, 169 | 208, 206, 202 | 161, 120, 102 |
| 3700 K, recorded until 2026-12-28 | 114, 108, 125 | 184, 169, 158 | 196, 125, 86 |
| **4300 K, chosen** | 115, 115, 135 | 184, 175, 167 | 196, 132, 99 |
| 5000 K | 116, 121, 146 | 184, 179, 175 | 195, 139, 112 |

- **4300 K stayed the recommendation.** The finished towers change nothing about it: blue minus red is 11, 20 and 30, against 35 in the overcast light, and it was 10, 20 and 30 before. White and red are the same to the last number.
- **The side of the tower that faces the sun** is where the blue suffers most. Blue minus red is -8, 5 and 15 there. At 3700 K the shaft is a warm grey there, and at 4300 K a cool one.
- **What the user sees** are the pictures of the church as it is, with a plain white ground and nave. There the ground throws more light back: at 4300 K the same places have 123, 123, 145 and 189, 181, 174. The steps between the three are alike.
- **2026-12-28: the user chose 4300 K.** It is recorded as one number, `AFTERNOON_KELVIN` in `rebuild/for_blender/pictures.py`.

## Left to other steps

- **What lies beyond the scan:** settled on 2026-12-28, see below.
- **Final film pictures:** drawn on 2026-12-29, see [the final look](#the-final-look).

## Around the church

**2026-12-28: the ground ends where the scan ends,** with a clean edge, and nothing is made up beyond it. The user decided it, and that there are no trees. The [map](../../../architecture/church-rebuild.md#amendments) has the words.

**The film pictures stand on a light neutral floor** that lies below the ground's side and fades into the horizon between 30 and 110 m from the middle. Without one the church floats and throws no shadow; a dark one is a black plain in the afternoon. The camera sees 205, 203, 200 of 255. The church gets back only as much light as from paving, 124, 117, 113, so that its shaded parts do not get brighter. The numbers are in `building.toml`.

**It leans as the ground does.** Since 2026-12-29 it is one plane, see [the final look](#the-final-look). The first floor began at the lower edge itself. Within 10 m its folds were gone, and from there it ran on level in each direction. It lost because waves lay on it in the low sun, and because it left a soft line at the far right of *main*, where the ground is higher than the camera: up to 33 of 255 from one row of pixels to the next. With the plane it is 3.

## For the final look

This is what was found before the last step of the arc, and how each point ended on 2026-12-29. What was built for it is in [the final look](#the-final-look).

Found on 2026-12-28 in the pictures of the finished nave and rear wing:

- **The shaded sides are very dark and blue in the late afternoon.** On *left-side* and *back-left* most marks disappear. **Solved:** four cameras have a sun of their own.
- **The slab beside the left bell chamber (233)** is too black and speckled. The scan shows a warm brown lump with a beige front edge. **Solved:** it is that now. In *belfry* most of it lies in shade and still looks black there.
- **The courses of the tiles** are a little too clear in *belfry*. **Solved:** the ends of the tiles have no extra dirt any more.
- **The back wall of the wing** has slightly too little violet. **Solved** with a red of its own.
- **The ledge behind the cover of the curved gable (33)** is lighter than in the scan. It belongs to the front. **Mostly solved:** it is a dark brown grey, and still lighter than the scan in places. The cover hides it in every film picture but *air*.

Found on 2026-12-29 in the pictures of the finished surroundings:

**The ground is not what makes the bell chambers dark.** Values of 255 in *main*, late afternoon, on the same four places as in the trial that chose the floor:

| Place | Approved ground | Trial with floor and paving | Finished ground |
| --- | --- | --- | --- |
| right chamber, front opening | 40, 37, 36 | 40, 37, 36 | 40, 37, 36 |
| left chamber, side opening | 117, 113, 111 | 117, 113, 111 | 117, 113, 110 |
| under the cornice | 154, 147, 144 | 148, 140, 136 | 144, 136, 135 |
| blue foot of the front | 133, 132, 149 | 133, 131, 148 | 133, 131, 148 |

- **Under the cornice it is 10 darker than with the approved ground,** because the real paving is darker than the plain one and throws less light up. **Left so:** the user approved *main* in this light, and more light from the sky takes the evening away.
- **The paving is dark in the low sun.** In *main* it has 134, 128, 124 in the overcast light and 111, 97, 90 in the afternoon, beside white steps. Its stones have the tone of the scan, measured from above in the overcast light. So a change belongs to the light and not to the stones. **Left so** in *main*, for the same reason.
- **The floor is not evenly lit in the afternoon.** In *main* and *back-left* soft waves lie on it, probably where the folds of the edge level out. In *back-left* it has 150, 143, 142 on the left and 47, 77, 106 on the right, because the shadow of the church ends there. In *air* a tongue of light, 127, 125, 131, lies in the shadow, 40, 70, 98, at the lower left edge. In the overcast light the floor is even. **Solved** by the plane: it has 133 to 137, 128 to 133, 124 to 139 on both sides of *main*, *back-left* and *air*. What is left are faint reddish and greenish spots, best seen in *air* and *right-side*, where walls and ground throw their colour on it.
- **The cut side of the ground is lighter than the paving** where the sun meets it: 171, 150, 132 against 111, 87, 81 in *right-side*. It reads as a clean edge, but it is the brightest line at the foot of the picture. **Left so:** with the plane the side is taller, and it reads as the base of an architect's model.
- ***back-right* and *back-left* would gain from cameras some metres closer.** The floor takes the lower quarter of both, and the edge rises and falls across it. In the afternoon *back-left* and *left-side* lie wholly in the shadow: their paving has 16, 28, 41 and 15, 25, 36. **Solved** by a longer lens and the new suns: the paving has about 105, 82, 75 there now. Cameras closer to the church lost.

## The final look

**2026-12-29: the nine film pictures are drawn as the user will judge them.** All values were chosen from trial pictures, which are in `out/church/plan-look/`. *main*, *straight-on* and *door* keep the light that the user approved: in none of them did a square of 10 pixels on the church move by more than 3 of 255.

### The floor is one plane

It is the highest plane, in the mean along the edge, that is nowhere above the lower edge of the ground's side: z = -0.451 - 0.0083 x + 0.0440 y. It leans by 2.6 degrees and is lit as if it were level, because the low sun would show that it leans. The side of the ground reaches down to it in the same material: by 11 to 28 cm in front, up to 18 cm on the right, up to 87 cm on the left, and 84 to 93 cm at the back. That piece exists only in the film pictures.

| Lost | Because |
| --- | --- |
| A level floor at the lowest place of the edge | At the back the side becomes a wall 4.2 m high |
| A plane fitted to the edge and lowered below it | In *main* the side is about twice as high at the front corner |
| The first floor, lit as if it were level | The waves are gone, but the edge still swings up and down, and shadows bend over the slopes |

### Four cameras have a sun of their own

The sun stands at 1, -0.42 as seen from the church. In these pictures it stands elsewhere, with the same height, strength and warmth, and the sky turns with it:

| Picture | Sun | What it does |
| --- | --- | --- |
| *left-side*, *air* | -1, -0.42 | the left side is lit as the right one is |
| *back-left* | -1, 0.35 | the long side is fully lit, and the back wall is grazed |
| *back-right* | 1, 0.35 | the same from the other side |

So the nine pictures do not show one moment.

| Lost | Because |
| --- | --- |
| Three times as much light from the sky | The marks can be seen, but the walls turn mauve and the white blue, and the evening is gone |
| A sun further behind the church, at 0.6 and 1.2 | Side and back are equally bright, and the building looks flat |
| The mirrored sun for the back too | The back wall stays black |
| Another sun for *belfry* | Its roof is in shade, but the bell chamber, which it is about, is well lit |

### The cameras at the back

Both have 32 mm in place of 28 and look a little higher. The whole church fills the width, and only a strip of floor is left. With 36 mm a tower is cut off. Four closer places lost: from there the side of the ground takes the place of the floor, or hides the foot of the church. Standing still has another reason: `surroundings/grass.py` makes the grass finer near these cameras. In *back-right* the end of the second handrail is cut off at the right edge.

### Four colours

| What | Before | Now |
| --- | --- | --- |
| Slab 233 | growth 0.9 to 1.0, at the front edge 0.4 to 0.5, no dust | growth 0.68 to 0.74, at the front edge 0.16 to 0.22, and dust, more where more grows |
| Ledges behind the cover (33) | bare cement | growth 0.66, dust 0.8 |
| Ends of the roof tiles | a little more dirt than the rest | the same as the rest. They keep their step of 1 cm, which was measured |
| Back wall of the wing | 182, 127, 100 with spots of 165, 124, 117 and 187, 145, 116 | 180, 121, 106 with spots of 163, 117, 124 and 185, 138, 121 |

The shape of the church did not change: all numbers of `church.npz` are the same as before.

### Large pictures

`film --large` draws them with 3840 by 2160 pixels. All nine took 8 minutes and 53 seconds with the graphics card. They have 160 samples for each pixel, as the usual ones do. 512 lost: they take about twice as long or more, and differ by 0.2 of 255 in the mean.
