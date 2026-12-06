module Game exposing
    ( Model
    , Move(..)
    , Options
    , Phase(..)
    , Trap(..)
    , Walk
    , airCost
    , applyMove
    , bountyAmount
    , destinationPath
    , destinations
    , formatMoney
    , hurricaneSkipTurns
    , init
    , initAt
    , initWithMap
    , isGameOver
    , isLost
    , isWon
    , maxTurns
    , moveOptions
    , optionsFor
    , revealStone
    , rollDie
    , seaCost
    , startMoney
    , syncOptions
    , tryMove
    , walkSeaCost
    )

{-| Pure game core of Aarrekartta: a single-player, Caribbean pirate
adaptation of Afrikan tähti (Peliko). No UI, no global randomness: the
`Random.Seed` is threaded through the `Model`.

Turn flow for the UI: `moveOptions model` lists every legal move; feed the
chosen one to `applyMove`. A rolling move (`Throw`, `SailFree`) starts a
`Walking` phase: the player picks one of `destinations model` and `WalkTo id`
walks its whole path (`destinationPath`); a thrown walk cannot be stopped
early. `log` holds Finnish event messages, newest first.


## Deviations from the Afrikan tähti rules (RulesPal numbers used)

  - Theme: Caribbean, see `Map` for the place mapping (Tortuga/cove = Tangier/
    Cairo, Port Royal = Cape Town, Cartagena = Gold Coast, Hurrikaaniranta =
    Slave Coast, Autiosaari = St. Helena, Mangrovesuo = Sahara).
  - Goal: the Star of Africa is replaced by **Aarressaaren aarre** (Treasure
    Island's treasure); it works exactly like the Star.
  - Currency: euros, shown as "300 €". Start 300, sea 100, air 500, topaz
    300, emerald 500, ruby 1000, Port Royal bounty 500.
  - Single player only; no rival race, no banknote denominations.
  - Coins: EVERY node except the two starts holds a face-down coin (path dots
    too), see `Stone.forSlots` for the mix (one treasure). Only the coin
    where a move ENDS is turned, for free (the steps walked through keep
    their coins face down); a turned coin is gone, so no coin is turned
    twice. Buying a coin for 100 and "roll 4-6 to turn it" are dropped:
    every move's end already turns the coin.
  - Movement: `Throw` rolls the die and the game lists every DESTINATION
    the player can reach with UP TO that many steps along simple paths (no
    node twice in a walk). The player taps one and the piece walks the whole
    path there (`WalkTo`); there are no choices on the way. Each destination
    has one path: a shortest one, the first found in the map's route order,
    so it is deterministic. Named places (red dots, starts, specials) and
    swamp dots do not stop a walk; only the node where it ends counts (coin,
    trap, bounty, win). A walk may switch between land and sea at a port it
    passes (path dots only have routes of one kind).
  - Sea fee: 100, charged whenever a walk leaves a port by sea (the start
    port or one it passes); without 100 € a walk cannot take to the sea
    there. Continuing from a sea dot on a later turn is free.
  - No money (< 100) at a port with sea routes: `SailFree` lets you sail up
    to 2 sea steps without rolling or paying (the RulesPal "move 2 spaces"
    rule): its destinations are 1 or 2 sea steps away.
  - Air: hot-air balloon ("ilmapallo") from a port to an air-linked port for
    500, no die. Air routes are sparse and only between ports (their dots are passed over). The coin at the
    landing port is turned too.
  - TreasureMap → TREASURE MAP (Aarrekartta): no race in single player, so the
    horseshoe coin is a treasure map: turning it shows the player a mini map
    with an X where the treasure lies, on the coin itself. The board shows
    nothing; reading the map is up to the player. If the treasure has already
    been found, the map is a keepsake with no effect.
  - Merirosvot (pirates, the old robber): take all your money.
  - Port Royal: +500 on the first arrival only.
  - Cartagena: gems found there pay double.
  - Hurrikaaniranta: a blank found there makes you skip 3 turns.
  - Autiosaari and Mangrovesuo: arriving traps you; each turn you roll, and
    1-2 frees you (the turn ends; you move next turn). From Autiosaari you may
    also fly away if you can afford it.
  - Win: bring the treasure to Tortuga or Merirosvojen poukama. A walk that
    reaches one of them with the treasure ends there and wins at once, even
    with steps left (the only other early end of a walk).
  - Fail state: after `maxTurns` (150) turns the game is lost ("the crew
    mutinies"). There is no other loss; pirates only empty your purse.
  - In `Planning` the player may always pass (`EndTurn`); a picked path is
    always walked to its end.

-}

import Dict exposing (Dict)
import Map exposing (Kind(..), Map, SpecialPlace(..), Transport(..))
import Random
import Stone exposing (Effect(..), Stone)



-- CONSTANTS


{-| Starting money.
-}
startMoney : Int
startMoney =
    300


{-| Fee for leaving a port by sea.
-}
seaCost : Int
seaCost =
    100


{-| Fee for a balloon flight.
-}
airCost : Int
airCost =
    500


{-| Port Royal bounty on first arrival.
-}
bountyAmount : Int
bountyAmount =
    500


{-| Turns skipped after a blank on the hurricane coast.
-}
hurricaneSkipTurns : Int
hurricaneSkipTurns =
    3


{-| Turn limit; exceeding it loses the game.
-}
maxTurns : Int
maxTurns =
    150


{-| Steps of a free sail.
-}
freeSailSteps : Int
freeSailSteps =
    2



-- TYPES


{-| One possible next step of a walk.
-}
type alias Step =
    { node : Int
    , transport : Transport
    }


{-| A walk in progress.

  - `roll`: the die result (`Nothing` for a free sail).
  - `remaining`: steps still allowed.
  - `transport`: the kind of the last step (a free sail is `Sea` from the start).
  - `path`: nodes of this walk, newest first; the last one is where it began.

-}
type alias Walk =
    { roll : Maybe Int
    , remaining : Int
    , transport : Maybe Transport
    , path : List Int
    }


{-| Where in the turn the game is.

  - `Planning`: start of a turn, choose what to do.
  - `Walking`: the die was thrown (or a free sail granted); step on.
  - `Won` / `Lost`: game finished.

-}
type Phase
    = Planning
    | Walking Walk
    | Won
    | Lost


{-| Being stuck somewhere until a 1 or 2 is rolled.
-}
type Trap
    = Marooned
    | InSwamp


{-| Every action the player can take.

  - `Throw`: roll the die and start a walk.
  - `SailFree`: no money at a port, sail up to 2 sea steps without rolling.
  - `Fly id`: balloon to an air-linked port for `airCost`.
  - `WalkTo id`: walk the whole path to one of `destinations` (after a
    throw or a free sail).
  - `RollToEscape`: roll to escape a trap; 1-2 frees you.
  - `EndTurn`: pass while `Planning`, or wait out a skipped turn.

-}
type Move
    = Throw
    | SailFree
    | Fly Int
    | WalkTo Int
    | RollToEscape
    | EndTurn


{-| The game state. The record is exposed so the UI can read anything it
needs; change it only through `applyMove`.

  - `stones`: face-down coins still on the map, by node id.
  - `turned`: coins turned so far, by the node they lay on.
  - `collected`: the nodes of the turned coins, newest first (turn order).
  - `lastTurned`: the node whose coin was turned most recently.
  - `log`: Finnish event messages, newest first.

-}
type alias Model =
    { map : Map
    , position : Int
    , money : Int
    , stones : Dict Int Stone
    , turned : Dict Int Stone
    , collected : List Int
    , lastTurned : Maybe Int
    , hasTreasure : Bool
    , phase : Phase
    , trap : Maybe Trap
    , skipTurns : Int
    , bountyClaimed : Bool
    , turn : Int
    , lastRoll : Maybe Int
    , seed : Random.Seed
    , log : List String
    }



-- INIT


{-| Start a new game: generate the map from the seed and place the coins.
-}
init : Int -> Model
init =
    initAt 2


{-| Start a new game at a map scale in half-steps (see `Map.generateAt`; 2 is
scale 1, the same game as `init`). The coin mix follows the map's slot count.
-}
initAt : Int -> Int -> Model
initAt scaleHalfSteps seedValue =
    let
        ( gameSeed, _ ) =
            Random.step Random.independentSeed (Random.initialSeed (seedValue + 1))
    in
    initWithMap (Map.generateAt scaleHalfSteps seedValue) gameSeed


{-| Start a new game on a given map with a given seed.
-}
initWithMap : Map -> Random.Seed -> Model
initWithMap map seed0 =
    let
        slots =
            Map.stoneSlots map

        coins =
            Stone.forSlots (List.length slots)

        ( keys, seed1 ) =
            Random.step (Random.list (List.length coins) (Random.float 0 1)) seed0

        shuffled =
            List.map2 Tuple.pair keys coins
                |> List.sortBy Tuple.first
                |> List.map Tuple.second
    in
    { map = map
    , position = Map.homeId
    , money = startMoney
    , stones = Dict.fromList (List.map2 Tuple.pair slots shuffled)
    , turned = Dict.empty
    , collected = []
    , lastTurned = Nothing
    , hasTreasure = False
    , phase = Planning
    , trap = Nothing
    , skipTurns = 0
    , bountyClaimed = False
    , turn = 1
    , lastRoll = Nothing
    , seed = seed1
    , log =
        [ "Tervetuloa Tortugaan! Etsi Aarressaaren aarre ja tuo se takaisin Tortugaan tai Merirosvojen poukamaan. Kukkarossasi on "
            ++ formatMoney startMoney
            ++ "."
        ]
    }



-- QUERIES


{-| Has the game been won?
-}
isWon : Model -> Bool
isWon model =
    model.phase == Won


{-| Has the game been lost (turn limit)?
-}
isLost : Model -> Bool
isLost model =
    model.phase == Lost


{-| Is the game finished (won or lost)?
-}
isGameOver : Model -> Bool
isGameOver model =
    isWon model || isLost model


{-| Format an amount of money in Finnish style ("300 €").
-}
formatMoney : Int -> String
formatMoney amount =
    String.fromInt amount ++ " €"


kindOf : Int -> Model -> Kind
kindOf id model =
    Map.getNode id model.map |> Maybe.map .kind |> Maybe.withDefault LandPath


currentKind : Model -> Kind
currentKind model =
    kindOf model.position model


placeName : Int -> Model -> String
placeName id model =
    Map.nodeName id model.map



-- RANDOMNESS


{-| Roll a six-sided die using the model's seed.
-}
rollDie : Model -> ( Int, Model )
rollDie model =
    let
        ( value, seed ) =
            Random.step (Random.int 1 6) model.seed
    in
    ( value, { model | seed = seed, lastRoll = Just value } )



-- WALKS


{-| Transport kinds the next step of a walk may use. A free sail is sea only.
Leaving a port by sea needs the sea fee. (A path dot only has routes of one
kind, so a walk can switch between land and sea only at a port.)
-}
walkTransports : Model -> Walk -> List Transport
walkTransports model walk =
    if walk.roll == Nothing then
        [ Sea ]

    else if Map.isStop (currentKind model) && model.money < seaCost then
        [ Land ]

    else
        [ Land, Sea ]


{-| The legal next steps of a walk: adjacent nodes along a usable transport,
not yet walked, while steps remain.
-}
stepsOf : Model -> Walk -> List Step
stepsOf model walk =
    if walk.remaining <= 0 then
        []

    else
        walkTransports model walk
            |> List.concatMap
                (\t ->
                    Map.neighbours t model.position model.map
                        |> List.filter (\n -> not (List.member n walk.path))
                        |> List.map (\n -> { node = n, transport = t })
                )
            |> List.foldr
                (\step acc ->
                    if List.any (\s -> s.node == step.node) acc then
                        acc

                    else
                        step :: acc
                )
                []


{-| The destinations of the walk in progress: every node it can reach with UP
TO its steps (the die value, or 2 for a free sail), each with the ONE path the
piece walks to it, starting at the current position. A breadth-first search
over the real step rules (fees, no revisits, the treasure winning at a goal
port), so each path is a shortest one, the first found in the map's route
order: deterministic.
-}
routesTo : Model -> List ( Int, List Int )
routesTo model =
    let
        explore queue found =
            case queue of
                [] ->
                    found

                ( state, pathRev ) :: rest ->
                    case state.phase of
                        Walking walk ->
                            let
                                fresh =
                                    stepsOf state walk
                                        |> List.filter (\st -> st.node /= model.position && not (List.any (\( d, _ ) -> d == st.node) found))

                                reached =
                                    List.map (\st -> ( st.node, takeStep st.node walk state, st.node :: pathRev )) fresh
                            in
                            explore
                                (rest ++ List.map (\( _, next, p ) -> ( next, p )) reached)
                                (found ++ List.map (\( d, _, p ) -> ( d, List.reverse p )) reached)

                        _ ->
                            explore rest found
    in
    case model.phase of
        Walking _ ->
            explore [ ( model, [ model.position ] ) ] []

        _ ->
            []


{-| Where the walk in progress can end (tap one to walk its whole path).
-}
destinations : Model -> List Int
destinations model =
    List.map Tuple.first (routesTo model)


{-| The path (node ids, from the current position) walked to a destination.
-}
destinationPath : Model -> Int -> Maybe (List Int)
destinationPath model dest =
    routesTo model |> List.filter (\( d, _ ) -> d == dest) |> List.head |> Maybe.map Tuple.second


pathSeaCost : Model -> List Int -> Int
pathSeaCost model path =
    List.map2 Tuple.pair path (List.drop 1 path)
        |> List.filter (\( a, b ) -> Map.isStop (kindOf a model) && List.member b (Map.neighbours Sea a model.map))
        |> List.length
        |> (*) seaCost


{-| Total sea fare (`seaCost` per port-to-sea departure) for walking to `dest`
in the current `Walking` phase. Returns `0` for `SailFree` (`roll == Nothing`)
or outside `Walking`.
-}
walkSeaCost : Model -> Int -> Int
walkSeaCost model dest =
    case model.phase of
        Walking walk ->
            if walk.roll == Nothing then
                0

            else
                case destinationPath model dest of
                    Just path ->
                        pathSeaCost model path

                    Nothing ->
                        0

        _ ->
            0


freshWalk : Model -> Walk
freshWalk model =
    { roll = Nothing, remaining = 0, transport = Nothing, path = [ model.position ] }



-- MOVE OPTIONS


{-| All moves that are legal right now.
-}
moveOptions : Model -> List Move
moveOptions model =
    case model.phase of
        Won ->
            []

        Lost ->
            []

        Walking _ ->
            List.map (Tuple.first >> WalkTo) (routesTo model)

        Planning ->
            if model.skipTurns > 0 then
                [ EndTurn ]

            else
                case model.trap of
                    Just Marooned ->
                        RollToEscape :: flyOptions model

                    Just InSwamp ->
                        [ RollToEscape ]

                    Nothing ->
                        planningOptions model


{-| `moveOptions`, remembered with the game state it was worked out for.
While walking, `moveOptions` runs a breadth-first search, so a UI that asks
on every frame keeps one of these instead.
-}
type alias Options =
    { game : Model
    , moves : List Move
    , seaCosts : Dict Int Int
    , sailTargets : List Int
    }


{-| The move options (and cached sea-route costs / free-sail targets) of a game
state, remembered with it so `routesTo` runs once per phase instead of on every frame.
-}
optionsFor : Model -> Options
optionsFor model =
    case model.phase of
        Walking walk ->
            let
                routes =
                    routesTo model

                costs =
                    if walk.roll == Nothing then
                        Dict.empty

                    else
                        routes
                            |> List.filterMap
                                (\( dest, path ) ->
                                    let
                                        cost =
                                            pathSeaCost model path
                                    in
                                    if cost > 0 then
                                        Just ( dest, cost )

                                    else
                                        Nothing
                                )
                            |> Dict.fromList
            in
            { game = model
            , moves = List.map (Tuple.first >> WalkTo) routes
            , seaCosts = costs
            , sailTargets = []
            }

        _ ->
            let
                moves =
                    moveOptions model

                sail =
                    if model.phase == Planning && List.member SailFree moves then
                        destinations (apply SailFree model)

                    else
                        []
            in
            { game = model
            , moves = moves
            , seaCosts = Dict.empty
            , sailTargets = sail
            }


{-| `cached` if it was worked out for this game state, else `optionsFor`.
(Elm's `==` returns at once for the same game value, so the check is cheap
when nothing changed.)
-}
syncOptions : Model -> Options -> Options
syncOptions model cached =
    if cached.game == model then
        cached

    else
        optionsFor model


planningOptions : Model -> List Move
planningOptions model =
    let
        canWalk =
            not (List.isEmpty (stepsOf model { remaining = 1, roll = Just 1, transport = Nothing, path = [ model.position ] }))

        throw =
            if canWalk then
                [ Throw ]

            else
                []

        sailFree =
            if
                Map.isStop (currentKind model)
                    && model.money
                    < seaCost
                    && not (List.isEmpty (Map.neighbours Sea model.position model.map))
            then
                [ SailFree ]

            else
                []
    in
    throw ++ sailFree ++ flyOptions model ++ [ EndTurn ]


flyOptions : Model -> List Move
flyOptions model =
    if Map.isStop (currentKind model) && model.money >= airCost then
        Map.flightStops model.position model.map |> List.map Fly

    else
        []



-- APPLYING MOVES


{-| Apply a move; illegal moves leave the model unchanged.
-}
applyMove : Move -> Model -> Model
applyMove move model =
    tryMove move model |> Result.withDefault model


{-| Apply a move, or explain (in Finnish) why it is not allowed.
-}
tryMove : Move -> Model -> Result String Model
tryMove move model =
    if List.member move (moveOptions model) then
        Ok (apply move model)

    else if isGameOver model then
        Err "Peli on päättynyt."

    else
        case move of
            Fly _ ->
                if model.money < airCost then
                    Err ("Rahat eivät riitä ilmapalloon (" ++ formatMoney airCost ++ ").")

                else
                    Err "Et voi lentää sinne nyt."

            WalkTo _ ->
                Err "Et voi kulkea sinne nyt."

            _ ->
                Err "Siirto ei ole sallittu nyt."


apply : Move -> Model -> Model
apply move model =
    case move of
        Throw ->
            let
                ( roll, rolled ) =
                    rollDie model

                base =
                    freshWalk rolled

                walk =
                    { base | roll = Just roll, remaining = roll }
            in
            { rolled | phase = Walking walk }
                |> addLog ("Heitit nopalla " ++ String.fromInt roll ++ ". Valitse määränpää.")

        SailFree ->
            let
                base =
                    freshWalk model
            in
            { model | phase = Walking { base | remaining = freeSailSteps, transport = Just Sea } }
                |> addLog "Kukkarosi on tyhjä, mutta kalastajat vievät sinut enintään 2 askelta merellä."

        Fly id ->
            { model | money = model.money - airCost, trap = Nothing, position = id }
                |> addLog ("Lensit ilmapallolla paikkaan " ++ placeName id model ++ " (" ++ formatMoney airCost ++ ").")
                |> revealStone
                |> arrive id

        WalkTo dest ->
            case destinationPath model dest of
                Just path ->
                    let
                        walked =
                            List.foldl
                                (\id m ->
                                    case m.phase of
                                        Walking w ->
                                            takeStep id w m

                                        _ ->
                                            m
                                )
                                model
                                (List.drop 1 path)
                    in
                    case walked.phase of
                        Walking _ ->
                            -- a free sail ended before its 2 steps
                            arrive walked.position (revealStone walked)

                        _ ->
                            walked

                Nothing ->
                    model

        RollToEscape ->
            let
                ( roll, rolled ) =
                    rollDie model
            in
            if roll <= 2 then
                { rolled | trap = Nothing }
                    |> addLog ("Heitit " ++ String.fromInt roll ++ " ja pääsit vapaaksi! Voit jatkaa seuraavalla vuorolla.")
                    |> endTurn

            else
                rolled
                    |> addLog ("Heitit " ++ String.fromInt roll ++ ". Olet yhä jumissa.")
                    |> endTurn

        EndTurn ->
            if model.skipTurns > 0 then
                { model | skipTurns = model.skipTurns - 1 }
                    |> addLog ("Odotat hurrikaanin laantumista. Vuoroja jäljellä: " ++ String.fromInt (model.skipTurns - 1) ++ ".")
                    |> endTurn

            else
                endTurn model


{-| One step of a walk: pay the sea fee if the walk leaves a port by sea and
move. Intermediate steps leave their coins face down; when the walk ends
(all steps used, or at a dead end) the coin there is turned.
-}
takeStep : Int -> Walk -> Model -> Model
takeStep id walk model =
    let
        transport =
            stepsOf model walk
                |> List.filter (\s -> s.node == id)
                |> List.head
                |> Maybe.map .transport
                |> Maybe.withDefault Land

        paid =
            if walk.roll /= Nothing && transport == Sea && Map.isStop (currentKind model) then
                { model | money = model.money - seaCost }
                    |> addLog ("Maksoit laivamatkasta " ++ formatMoney seaCost ++ ".")

            else
                model

        walked =
            { walk | remaining = walk.remaining - 1, transport = Just transport, path = id :: walk.path }

        moved =
            { paid | position = id, phase = Walking walked }
    in
    if model.hasTreasure && kindOf id model == Start then
        -- carrying the treasure into a goal port wins at once, mid-walk too
        arrive id moved

    else if List.isEmpty (stepsOf moved walked) then
        -- all steps used (or the route is blocked); only the end coin is turned
        arrive id (revealStone moved)

    else
        moved


{-| Resolve the end of a move at a node (the coin there is already turned).
-}
arrive : Int -> Model -> Model
arrive id model =
    let
        moved =
            { model | position = id, phase = Planning }

        kind =
            kindOf id model

        named =
            if Map.isStop kind then
                addLog ("Saavuit paikkaan " ++ placeName id model ++ ".") moved

            else
                moved
    in
    case kind of
        Start ->
            if model.hasTreasure then
                { named | phase = Won }
                    |> addLog "Toit Aarressaaren aarteen turvaan! Voitit pelin!"

            else
                endTurn named

        Special Bounty ->
            if named.bountyClaimed then
                endTurn named

            else
                { named | money = named.money + bountyAmount, bountyClaimed = True }
                    |> addLog ("Kuvernööri maksoi kaapparipalkkion: " ++ formatMoney bountyAmount ++ "!")
                    |> endTurn

        Special Swamp ->
            { named | trap = Just InSwamp }
                |> addLog "Jouduit mangrovesuohon! Pääset pois heittämällä 1 tai 2."
                |> endTurn

        Island ->
            { named | trap = Just Marooned }
                |> addLog "Jäit autiosaarelle! Pääset pois heittämällä 1 tai 2 (tai lentämällä)."
                |> endTurn

        _ ->
            endTurn named


{-| Turn over the coin where the player stands and apply its effect. Does
nothing if there is no face-down coin here. Does not end the turn.
-}
revealStone : Model -> Model
revealStone model =
    case Dict.get model.position model.stones of
        Nothing ->
            model

        Just stone ->
            let
                kind =
                    currentKind model

                base =
                    { model
                        | stones = Dict.remove model.position model.stones
                        , turned = Dict.insert model.position stone model.turned
                        , collected = model.position :: model.collected
                        , lastTurned = Just model.position
                    }
            in
            case Stone.effect stone of
                GainMoney amount ->
                    let
                        total =
                            if kind == Special TreasurePort then
                                amount * 2

                            else
                                amount

                        note =
                            if total /= amount then
                                " Cartagenassa jalokivi on kaksinkertaisen arvoinen!"

                            else
                                ""
                    in
                    { base | money = base.money + total }
                        |> addLog ("Löysit: " ++ Stone.name stone ++ "! Saat " ++ formatMoney total ++ "." ++ note)

                LoseAllMoney ->
                    { base | money = 0 }
                        |> addLog "Merirosvot veivät kaikki rahasi."

                FindTreasure ->
                    { base | hasTreasure = True }
                        |> addLog "Löysit Aarressaaren aarteen! Vie se Tortugaan tai Merirosvojen poukamaan."

                Clue ->
                    giveClue base

                NoEffect ->
                    if kind == Special HurricaneCoast then
                        { base | skipTurns = hurricaneSkipTurns }
                            |> addLog ("Tyhjä kolikko, ja hurrikaani iskee! Menetät " ++ String.fromInt hurricaneSkipTurns ++ " vuoroa.")

                    else
                        addLog "Kolikko oli tyhjä." base


{-| A treasure map: its coin face shows where the treasure lies (see
`View.Map.mapOnCoin`), and the board stays as it is. Once the treasure is found
it is only a keepsake.
-}
giveClue : Model -> Model
giveClue model =
    case Dict.toList model.stones |> List.filter (\( _, stone ) -> stone == Stone.Treasure) |> List.head of
        Just _ ->
            addLog "Löysit aarrekartan! Tutki kolikon karttaa, sieltä löytyy aarre." model

        Nothing ->
            addLog "Löysit aarrekartan, mutta aarre on jo löytynyt." model


endTurn : Model -> Model
endTurn model =
    if model.turn >= maxTurns then
        { model | phase = Lost }
            |> addLog "Miehistö kyllästyi etsintään ja nousi kapinaan. Peli päättyi."

    else
        { model | turn = model.turn + 1, phase = Planning }


addLog : String -> Model -> Model
addLog message model =
    { model | log = message :: model.log }
