# All Assemble: 250-step reward track

Source: live read from the game on the phone, build V6.18, 2026-12-14 17:02.
The game reported `n=250` steps, current step 5, `claimIdx` 0. All 250 rows are present, no gaps.
Each row is what the game returns for that step: item id, count, and the big flag.
The 250 rows come from the anniversary treasure-hunt mission config. The All Assemble screen is a
separate pool panel; it is described in its own section below.

## What the data proves

| Rule | Value |
|---|---|
| Steps | 250 |
| Big steps | 50, every 5th step (5, 10, ... 250) |
| Step 1 | diamond 10002 x100 |
| Steps 3, 7, 9, 12, 14, 17, 19 | anniversary_lottery_core 10066 x3 |
| All other non-big steps | anniversary_exchange_key 10068 x40 |
| Big step 5 | diamond 10002 x500 |
| Big step 15 | diamond 10002 x1000 |
| Big steps 10, 25, 35 | 110001 x1 |
| Big steps 20, 30, 40 | 120001 x1 |
| Big steps 45 to 250 | anniversary_exchange_key 10068 x120 |

Item 110001 has no name in the item table. Item 120001 has no name either.
Both have a config row with numbers only, no text:
110001 -> `1=110001, 2=5, 3=1, 4=110001, 5=323, 6=110102, 8=14, 9=6, 12=0, 14={1=30}`.
120001 -> `1=120001, 2=5, 3=1, 4=120001, 5=320, 6=110102, 8=14, 9=6, 12=0, 14={1=30}`.
So the prize is present with an id and a count. Only its name is missing from the data.

## Answer on the top prize

The big steps always exist. There are 50, one every 5th step to 250. No big step is missing.
Every big step has an item id and a count.
The special x1 prize is not on every big step. It is on steps 10, 20, 25, 30, 35 and 40 only.
From step 45 to 250, every big step is 120 exchange keys (10068).
Items 110001 and 120001 have no name in the data. They are present, with a count, but they are not labeled.

## The All Assemble pool screen

The All Assemble screen is a 10-tile draw pool, not the 250-step list.
The panel reported these 10 reward ids, in its own list order:

| Pool slot | Reward id | Claimed |
|---:|---:|:--:|
| 1 | 120602 | yes |
| 2 | 130602 | no |
| 3 | 110602 | no |
| 4 | 10001 | no |
| 5 | 10002 | no |
| 6 | 10008 | no |
| 7 | 10064 | no |
| 8 | 10066 | no |
| 9 | 10064 | no |
| 10 | 10066 | no |

The panel's own `_roleSkinIds` field held one id: 120602.
A separate skin read returned `-1=112071, -2=122071, -3=102071`, count 3.
Draw count: `num=1, draw={1=4}`. The screen shows `Resets Remaining 6/10` and `Pool Cost 10`.

The slot order is the panel's list order. It is not proven to be the tile order on screen.
The open top-left tile shows a coin with 20000. The list's first entry is 120602.
So the id under each tile is not known yet.

## Full 250 rows

The row number is the index the game's own `readMsReward(i)` uses.
I did not check this order against the on-screen list, because the open screen shows the pool.

| Step | Item id | Count | Item | Big |
|---:|---:|---:|---|:--:|
| 1 | 10002 | 100 | diamond |  |
| 2 | 10068 | 40 | anniversary_exchange_key |  |
| 3 | 10066 | 3 | anniversary_lottery_core |  |
| 4 | 10068 | 40 | anniversary_exchange_key |  |
| 5 | 10002 | 500 | diamond | yes |
| 6 | 10068 | 40 | anniversary_exchange_key |  |
| 7 | 10066 | 3 | anniversary_lottery_core |  |
| 8 | 10068 | 40 | anniversary_exchange_key |  |
| 9 | 10066 | 3 | anniversary_lottery_core |  |
| 10 | 110001 | 1 | UNNAMED (id 110001) | yes |
| 11 | 10068 | 40 | anniversary_exchange_key |  |
| 12 | 10066 | 3 | anniversary_lottery_core |  |
| 13 | 10068 | 40 | anniversary_exchange_key |  |
| 14 | 10066 | 3 | anniversary_lottery_core |  |
| 15 | 10002 | 1000 | diamond | yes |
| 16 | 10068 | 40 | anniversary_exchange_key |  |
| 17 | 10066 | 3 | anniversary_lottery_core |  |
| 18 | 10068 | 40 | anniversary_exchange_key |  |
| 19 | 10066 | 3 | anniversary_lottery_core |  |
| 20 | 120001 | 1 | UNNAMED (id 120001) | yes |
| 21 | 10068 | 40 | anniversary_exchange_key |  |
| 22 | 10068 | 40 | anniversary_exchange_key |  |
| 23 | 10068 | 40 | anniversary_exchange_key |  |
| 24 | 10068 | 40 | anniversary_exchange_key |  |
| 25 | 110001 | 1 | UNNAMED (id 110001) | yes |
| 26 | 10068 | 40 | anniversary_exchange_key |  |
| 27 | 10068 | 40 | anniversary_exchange_key |  |
| 28 | 10068 | 40 | anniversary_exchange_key |  |
| 29 | 10068 | 40 | anniversary_exchange_key |  |
| 30 | 120001 | 1 | UNNAMED (id 120001) | yes |
| 31 | 10068 | 40 | anniversary_exchange_key |  |
| 32 | 10068 | 40 | anniversary_exchange_key |  |
| 33 | 10068 | 40 | anniversary_exchange_key |  |
| 34 | 10068 | 40 | anniversary_exchange_key |  |
| 35 | 110001 | 1 | UNNAMED (id 110001) | yes |
| 36 | 10068 | 40 | anniversary_exchange_key |  |
| 37 | 10068 | 40 | anniversary_exchange_key |  |
| 38 | 10068 | 40 | anniversary_exchange_key |  |
| 39 | 10068 | 40 | anniversary_exchange_key |  |
| 40 | 120001 | 1 | UNNAMED (id 120001) | yes |
| 41 | 10068 | 40 | anniversary_exchange_key |  |
| 42 | 10068 | 40 | anniversary_exchange_key |  |
| 43 | 10068 | 40 | anniversary_exchange_key |  |
| 44 | 10068 | 40 | anniversary_exchange_key |  |
| 45 | 10068 | 120 | anniversary_exchange_key | yes |
| 46 | 10068 | 40 | anniversary_exchange_key |  |
| 47 | 10068 | 40 | anniversary_exchange_key |  |
| 48 | 10068 | 40 | anniversary_exchange_key |  |
| 49 | 10068 | 40 | anniversary_exchange_key |  |
| 50 | 10068 | 120 | anniversary_exchange_key | yes |
| 51 | 10068 | 40 | anniversary_exchange_key |  |
| 52 | 10068 | 40 | anniversary_exchange_key |  |
| 53 | 10068 | 40 | anniversary_exchange_key |  |
| 54 | 10068 | 40 | anniversary_exchange_key |  |
| 55 | 10068 | 120 | anniversary_exchange_key | yes |
| 56 | 10068 | 40 | anniversary_exchange_key |  |
| 57 | 10068 | 40 | anniversary_exchange_key |  |
| 58 | 10068 | 40 | anniversary_exchange_key |  |
| 59 | 10068 | 40 | anniversary_exchange_key |  |
| 60 | 10068 | 120 | anniversary_exchange_key | yes |
| 61 | 10068 | 40 | anniversary_exchange_key |  |
| 62 | 10068 | 40 | anniversary_exchange_key |  |
| 63 | 10068 | 40 | anniversary_exchange_key |  |
| 64 | 10068 | 40 | anniversary_exchange_key |  |
| 65 | 10068 | 120 | anniversary_exchange_key | yes |
| 66 | 10068 | 40 | anniversary_exchange_key |  |
| 67 | 10068 | 40 | anniversary_exchange_key |  |
| 68 | 10068 | 40 | anniversary_exchange_key |  |
| 69 | 10068 | 40 | anniversary_exchange_key |  |
| 70 | 10068 | 120 | anniversary_exchange_key | yes |
| 71 | 10068 | 40 | anniversary_exchange_key |  |
| 72 | 10068 | 40 | anniversary_exchange_key |  |
| 73 | 10068 | 40 | anniversary_exchange_key |  |
| 74 | 10068 | 40 | anniversary_exchange_key |  |
| 75 | 10068 | 120 | anniversary_exchange_key | yes |
| 76 | 10068 | 40 | anniversary_exchange_key |  |
| 77 | 10068 | 40 | anniversary_exchange_key |  |
| 78 | 10068 | 40 | anniversary_exchange_key |  |
| 79 | 10068 | 40 | anniversary_exchange_key |  |
| 80 | 10068 | 120 | anniversary_exchange_key | yes |
| 81 | 10068 | 40 | anniversary_exchange_key |  |
| 82 | 10068 | 40 | anniversary_exchange_key |  |
| 83 | 10068 | 40 | anniversary_exchange_key |  |
| 84 | 10068 | 40 | anniversary_exchange_key |  |
| 85 | 10068 | 120 | anniversary_exchange_key | yes |
| 86 | 10068 | 40 | anniversary_exchange_key |  |
| 87 | 10068 | 40 | anniversary_exchange_key |  |
| 88 | 10068 | 40 | anniversary_exchange_key |  |
| 89 | 10068 | 40 | anniversary_exchange_key |  |
| 90 | 10068 | 120 | anniversary_exchange_key | yes |
| 91 | 10068 | 40 | anniversary_exchange_key |  |
| 92 | 10068 | 40 | anniversary_exchange_key |  |
| 93 | 10068 | 40 | anniversary_exchange_key |  |
| 94 | 10068 | 40 | anniversary_exchange_key |  |
| 95 | 10068 | 120 | anniversary_exchange_key | yes |
| 96 | 10068 | 40 | anniversary_exchange_key |  |
| 97 | 10068 | 40 | anniversary_exchange_key |  |
| 98 | 10068 | 40 | anniversary_exchange_key |  |
| 99 | 10068 | 40 | anniversary_exchange_key |  |
| 100 | 10068 | 120 | anniversary_exchange_key | yes |
| 101 | 10068 | 40 | anniversary_exchange_key |  |
| 102 | 10068 | 40 | anniversary_exchange_key |  |
| 103 | 10068 | 40 | anniversary_exchange_key |  |
| 104 | 10068 | 40 | anniversary_exchange_key |  |
| 105 | 10068 | 120 | anniversary_exchange_key | yes |
| 106 | 10068 | 40 | anniversary_exchange_key |  |
| 107 | 10068 | 40 | anniversary_exchange_key |  |
| 108 | 10068 | 40 | anniversary_exchange_key |  |
| 109 | 10068 | 40 | anniversary_exchange_key |  |
| 110 | 10068 | 120 | anniversary_exchange_key | yes |
| 111 | 10068 | 40 | anniversary_exchange_key |  |
| 112 | 10068 | 40 | anniversary_exchange_key |  |
| 113 | 10068 | 40 | anniversary_exchange_key |  |
| 114 | 10068 | 40 | anniversary_exchange_key |  |
| 115 | 10068 | 120 | anniversary_exchange_key | yes |
| 116 | 10068 | 40 | anniversary_exchange_key |  |
| 117 | 10068 | 40 | anniversary_exchange_key |  |
| 118 | 10068 | 40 | anniversary_exchange_key |  |
| 119 | 10068 | 40 | anniversary_exchange_key |  |
| 120 | 10068 | 120 | anniversary_exchange_key | yes |
| 121 | 10068 | 40 | anniversary_exchange_key |  |
| 122 | 10068 | 40 | anniversary_exchange_key |  |
| 123 | 10068 | 40 | anniversary_exchange_key |  |
| 124 | 10068 | 40 | anniversary_exchange_key |  |
| 125 | 10068 | 120 | anniversary_exchange_key | yes |
| 126 | 10068 | 40 | anniversary_exchange_key |  |
| 127 | 10068 | 40 | anniversary_exchange_key |  |
| 128 | 10068 | 40 | anniversary_exchange_key |  |
| 129 | 10068 | 40 | anniversary_exchange_key |  |
| 130 | 10068 | 120 | anniversary_exchange_key | yes |
| 131 | 10068 | 40 | anniversary_exchange_key |  |
| 132 | 10068 | 40 | anniversary_exchange_key |  |
| 133 | 10068 | 40 | anniversary_exchange_key |  |
| 134 | 10068 | 40 | anniversary_exchange_key |  |
| 135 | 10068 | 120 | anniversary_exchange_key | yes |
| 136 | 10068 | 40 | anniversary_exchange_key |  |
| 137 | 10068 | 40 | anniversary_exchange_key |  |
| 138 | 10068 | 40 | anniversary_exchange_key |  |
| 139 | 10068 | 40 | anniversary_exchange_key |  |
| 140 | 10068 | 120 | anniversary_exchange_key | yes |
| 141 | 10068 | 40 | anniversary_exchange_key |  |
| 142 | 10068 | 40 | anniversary_exchange_key |  |
| 143 | 10068 | 40 | anniversary_exchange_key |  |
| 144 | 10068 | 40 | anniversary_exchange_key |  |
| 145 | 10068 | 120 | anniversary_exchange_key | yes |
| 146 | 10068 | 40 | anniversary_exchange_key |  |
| 147 | 10068 | 40 | anniversary_exchange_key |  |
| 148 | 10068 | 40 | anniversary_exchange_key |  |
| 149 | 10068 | 40 | anniversary_exchange_key |  |
| 150 | 10068 | 120 | anniversary_exchange_key | yes |
| 151 | 10068 | 40 | anniversary_exchange_key |  |
| 152 | 10068 | 40 | anniversary_exchange_key |  |
| 153 | 10068 | 40 | anniversary_exchange_key |  |
| 154 | 10068 | 40 | anniversary_exchange_key |  |
| 155 | 10068 | 120 | anniversary_exchange_key | yes |
| 156 | 10068 | 40 | anniversary_exchange_key |  |
| 157 | 10068 | 40 | anniversary_exchange_key |  |
| 158 | 10068 | 40 | anniversary_exchange_key |  |
| 159 | 10068 | 40 | anniversary_exchange_key |  |
| 160 | 10068 | 120 | anniversary_exchange_key | yes |
| 161 | 10068 | 40 | anniversary_exchange_key |  |
| 162 | 10068 | 40 | anniversary_exchange_key |  |
| 163 | 10068 | 40 | anniversary_exchange_key |  |
| 164 | 10068 | 40 | anniversary_exchange_key |  |
| 165 | 10068 | 120 | anniversary_exchange_key | yes |
| 166 | 10068 | 40 | anniversary_exchange_key |  |
| 167 | 10068 | 40 | anniversary_exchange_key |  |
| 168 | 10068 | 40 | anniversary_exchange_key |  |
| 169 | 10068 | 40 | anniversary_exchange_key |  |
| 170 | 10068 | 120 | anniversary_exchange_key | yes |
| 171 | 10068 | 40 | anniversary_exchange_key |  |
| 172 | 10068 | 40 | anniversary_exchange_key |  |
| 173 | 10068 | 40 | anniversary_exchange_key |  |
| 174 | 10068 | 40 | anniversary_exchange_key |  |
| 175 | 10068 | 120 | anniversary_exchange_key | yes |
| 176 | 10068 | 40 | anniversary_exchange_key |  |
| 177 | 10068 | 40 | anniversary_exchange_key |  |
| 178 | 10068 | 40 | anniversary_exchange_key |  |
| 179 | 10068 | 40 | anniversary_exchange_key |  |
| 180 | 10068 | 120 | anniversary_exchange_key | yes |
| 181 | 10068 | 40 | anniversary_exchange_key |  |
| 182 | 10068 | 40 | anniversary_exchange_key |  |
| 183 | 10068 | 40 | anniversary_exchange_key |  |
| 184 | 10068 | 40 | anniversary_exchange_key |  |
| 185 | 10068 | 120 | anniversary_exchange_key | yes |
| 186 | 10068 | 40 | anniversary_exchange_key |  |
| 187 | 10068 | 40 | anniversary_exchange_key |  |
| 188 | 10068 | 40 | anniversary_exchange_key |  |
| 189 | 10068 | 40 | anniversary_exchange_key |  |
| 190 | 10068 | 120 | anniversary_exchange_key | yes |
| 191 | 10068 | 40 | anniversary_exchange_key |  |
| 192 | 10068 | 40 | anniversary_exchange_key |  |
| 193 | 10068 | 40 | anniversary_exchange_key |  |
| 194 | 10068 | 40 | anniversary_exchange_key |  |
| 195 | 10068 | 120 | anniversary_exchange_key | yes |
| 196 | 10068 | 40 | anniversary_exchange_key |  |
| 197 | 10068 | 40 | anniversary_exchange_key |  |
| 198 | 10068 | 40 | anniversary_exchange_key |  |
| 199 | 10068 | 40 | anniversary_exchange_key |  |
| 200 | 10068 | 120 | anniversary_exchange_key | yes |
| 201 | 10068 | 40 | anniversary_exchange_key |  |
| 202 | 10068 | 40 | anniversary_exchange_key |  |
| 203 | 10068 | 40 | anniversary_exchange_key |  |
| 204 | 10068 | 40 | anniversary_exchange_key |  |
| 205 | 10068 | 120 | anniversary_exchange_key | yes |
| 206 | 10068 | 40 | anniversary_exchange_key |  |
| 207 | 10068 | 40 | anniversary_exchange_key |  |
| 208 | 10068 | 40 | anniversary_exchange_key |  |
| 209 | 10068 | 40 | anniversary_exchange_key |  |
| 210 | 10068 | 120 | anniversary_exchange_key | yes |
| 211 | 10068 | 40 | anniversary_exchange_key |  |
| 212 | 10068 | 40 | anniversary_exchange_key |  |
| 213 | 10068 | 40 | anniversary_exchange_key |  |
| 214 | 10068 | 40 | anniversary_exchange_key |  |
| 215 | 10068 | 120 | anniversary_exchange_key | yes |
| 216 | 10068 | 40 | anniversary_exchange_key |  |
| 217 | 10068 | 40 | anniversary_exchange_key |  |
| 218 | 10068 | 40 | anniversary_exchange_key |  |
| 219 | 10068 | 40 | anniversary_exchange_key |  |
| 220 | 10068 | 120 | anniversary_exchange_key | yes |
| 221 | 10068 | 40 | anniversary_exchange_key |  |
| 222 | 10068 | 40 | anniversary_exchange_key |  |
| 223 | 10068 | 40 | anniversary_exchange_key |  |
| 224 | 10068 | 40 | anniversary_exchange_key |  |
| 225 | 10068 | 120 | anniversary_exchange_key | yes |
| 226 | 10068 | 40 | anniversary_exchange_key |  |
| 227 | 10068 | 40 | anniversary_exchange_key |  |
| 228 | 10068 | 40 | anniversary_exchange_key |  |
| 229 | 10068 | 40 | anniversary_exchange_key |  |
| 230 | 10068 | 120 | anniversary_exchange_key | yes |
| 231 | 10068 | 40 | anniversary_exchange_key |  |
| 232 | 10068 | 40 | anniversary_exchange_key |  |
| 233 | 10068 | 40 | anniversary_exchange_key |  |
| 234 | 10068 | 40 | anniversary_exchange_key |  |
| 235 | 10068 | 120 | anniversary_exchange_key | yes |
| 236 | 10068 | 40 | anniversary_exchange_key |  |
| 237 | 10068 | 40 | anniversary_exchange_key |  |
| 238 | 10068 | 40 | anniversary_exchange_key |  |
| 239 | 10068 | 40 | anniversary_exchange_key |  |
| 240 | 10068 | 120 | anniversary_exchange_key | yes |
| 241 | 10068 | 40 | anniversary_exchange_key |  |
| 242 | 10068 | 40 | anniversary_exchange_key |  |
| 243 | 10068 | 40 | anniversary_exchange_key |  |
| 244 | 10068 | 40 | anniversary_exchange_key |  |
| 245 | 10068 | 120 | anniversary_exchange_key | yes |
| 246 | 10068 | 40 | anniversary_exchange_key |  |
| 247 | 10068 | 40 | anniversary_exchange_key |  |
| 248 | 10068 | 40 | anniversary_exchange_key |  |
| 249 | 10068 | 40 | anniversary_exchange_key |  |
| 250 | 10068 | 120 | anniversary_exchange_key | yes |
