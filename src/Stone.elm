module Stone exposing
    ( Stone(..), Effect(..)
    , fullSet, placed, spareBlanks, forSlots
    , effect, name, isGem, count
    )

{-| The face-down coins (treasure markers) lying on the map.

The RulesPal rulebook box holds 33 stones, of which 3 blanks are spares, so 30
are `placed`. Aarrekartta puts a coin on every map node except the two
starts, so `forSlots` scales that 30-stone mix to the number of nodes.

@docs Stone, Effect
@docs fullSet, placed, spareBlanks, forSlots
@docs effect, name, isGem, count

-}


{-| A single coin. `Treasure` is Aarressaaren aarre, the goal (the Star of
Africa of the original game).
-}
type Stone
    = Treasure
    | Ruby
    | Emerald
    | Topaz
    | Pirates
    | TreasureMap
    | Blank


{-| What revealing a stone does to the explorer. Location-dependent tweaks
(double gems on the Gold Coast, skipping turns for a blank on the Storm Coast)
are applied by `Game`.
-}
type Effect
    = GainMoney Int
    | LoseAllMoney
    | FindTreasure
    | Clue
    | NoEffect


{-| Number of spare blank stones that stay in the box.
-}
spareBlanks : Int
spareBlanks =
    3


{-| All 33 stones in the box.
-}
fullSet : List Stone
fullSet =
    placed ++ List.repeat spareBlanks Blank


{-| The 30 stones that are placed on the map (spare blanks removed).
-}
placed : List Stone
placed =
    List.concat
        [ [ Treasure ]
        , List.repeat 2 Ruby
        , List.repeat 3 Emerald
        , List.repeat 4 Topaz
        , List.repeat 3 Pirates
        , List.repeat 5 TreasureMap
        , List.repeat 12 Blank
        ]


{-| A coin mix for `slots` nodes: exactly one treasure, every other kind of
`placed` scaled by `slots / 30` (rounded), and blanks filling the rest. With
fewer than 30 slots the blanks may run out; the list is then cut to `slots`
(the treasure always stays). With 6 slots or more (the small maps of the
larger map scales) there is at least one of every kind but the blank.
-}
forSlots : Int -> List Stone
forSlots slots =
    let
        base =
            List.length placed

        atLeast =
            if slots >= 6 then
                1

            else
                0

        scaled stone =
            List.repeat (max atLeast (round (toFloat (count stone placed * slots) / toFloat base))) stone

        valued =
            Treasure :: List.concatMap scaled [ Ruby, Emerald, Topaz, Pirates, TreasureMap ]
    in
    List.take slots (valued ++ List.repeat (slots - List.length valued) Blank)


{-| How many of the given stone kind are in a list.
-}
count : Stone -> List Stone -> Int
count stone stones =
    List.length (List.filter ((==) stone) stones)


{-| The effect of revealing a stone.
-}
effect : Stone -> Effect
effect stone =
    case stone of
        Treasure ->
            FindTreasure

        Ruby ->
            GainMoney 1000

        Emerald ->
            GainMoney 500

        Topaz ->
            GainMoney 300

        Pirates ->
            LoseAllMoney

        TreasureMap ->
            Clue

        Blank ->
            NoEffect


{-| Is the stone a gem (pays money)?
-}
isGem : Stone -> Bool
isGem stone =
    case effect stone of
        GainMoney _ ->
            True

        _ ->
            False


{-| Finnish name of the stone (nominative).
-}
name : Stone -> String
name stone =
    case stone of
        Treasure ->
            "Aarressaaren aarre"

        Ruby ->
            "rubiini"

        Emerald ->
            "smaragdi"

        Topaz ->
            "topaasi"

        Pirates ->
            "merirosvot"

        TreasureMap ->
            "aarrekartta"

        Blank ->
            "tyhjä kolikko"
