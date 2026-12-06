port module Main exposing (Model, Msg(..), dieKey, dieMove, dieMoveWith, initModel, main, musicFor, nextScale, scaleChoices, soundsFor, tapMove, tapMoveWith, update, validScale, view)

{-| Aarrekartta: the Browser.element wiring around `Game`.

The screen is only the map, the piece and the die. The die starts on a free
sea spot; drag it and let go to throw it (or just to move it when no throw is
due). The die rolls where it is released and stays there while you tap the
highlighted next steps one at a time, walking exactly the thrown number
(through named places and swamp dots) unless a dead end blocks the walk. A
page reload is a new game (the seed comes from `Math.random()` in `main.js`).

Sounds and music go out through the `audio` port to `src/audio.js` (Web
Audio, started on the first tap); the only extra control is a mute icon.
The portrait menu also picks the map scale (`mapScale`), which `main.js`
remembers through the `storePref` port.

-}

import Browser
import Browser.Dom
import Browser.Events
import Browser.Navigation
import Dice
import Dict
import Game exposing (Move(..), Phase(..))
import Html exposing (Html, div, img, text)
import Html.Attributes exposing (alt, attribute, class, src, style, tabindex)
import Html.Events exposing (custom, on, onClick, preventDefaultOn)
import Html.Lazy
import Json.Decode as D
import Postcard
import Process
import Random
import Stone exposing (Stone(..))
import Svg
import Svg.Attributes as SA
import Task
import Theme exposing (Theme)
import View.Map exposing (Flight, Layout)


type alias Drag =
    { startX : Float
    , startY : Float
    , grabX : Float
    , grabY : Float
    }


{-| A coin turned on a move whose postcard(s) are showing first: its flip,
reveal sounds, and purse drop wait until the postcard(s) close.
-}
type alias PendingCoin =
    { id : Int
    , stone : Stone
    , moneyBefore : Int
    , hadTreasure : Bool
    , moneyDrop : Maybe Int
    , sfx : List String
    }


type alias Model =
    { game : Game.Model
    , rolling : Bool
    , throws : Int
    , drag : Maybe Drag
    , dieAt : Maybe ( Float, Float )
    , width : Float
    , height : Float
    , restSpot : ( Float, Float )
    , compass : ( Float, Float )
    , decorations : { monster : ( Float, Float ), sketch : ( Float, Float ) }
    , keepClear : List ( Float, Float )
    , flight : Maybe Flight
    , moving : Int
    , facingLeft : Bool
    , earlyEnd : Maybe Int
    , moneyDrop : Maybe Int
    , muted : Bool
    , flipping : Maybe Int
    , pendingCoin : Maybe PendingCoin
    , walkAnim : Maybe WalkAnim
    , flyMode : Bool
    , sailMode : Bool
    , theme : Theme
    , themeChosen : Bool
    , mapScale : Int
    , admired : Maybe ( Int, Int )
    , postcards : Postcard.Deck
    , shippedPostcards : List String
    , albums : Dict.Dict String (List Postcard.Event)
    , viewing : Maybe Postcard.Event
    , freshStamp : Maybe Postcard.Event
    , stampFocus : Maybe Postcard.Event
    , board : View.Map.Board
    , options : Game.Options
    , boardRender : BoardRender
    }


{-| Pure-data snapshot of everything `View.Map.view` and `View.Map.coinLayer`
need. Rebuilt in `withCaches` (never on `DragMove`), so `Html.Lazy.lazy` skips
the entire SVG board while the die is being dragged.
-}
type alias BoardRender =
    { board : View.Map.Board
    , game : Game.Model
    , options : Game.Options
    , busy : Bool
    , flight : Maybe Flight
    , compass : ( Float, Float )
    , moving : Bool
    , facingLeft : Bool
    , earlyEnd : Maybe Int
    , moneyDrop : Maybe Int
    , flipping : Maybe Int
    , decorations : { monster : ( Float, Float ), sketch : ( Float, Float ) }
    , theme : Theme
    , flyMode : Bool
    , sailMode : Bool
    , admired : Maybe Int
    , walking : Maybe ( List Int, Int )
    , album : List Postcard.Event
    , stamps : List View.Map.Stamp
    , freshStamp : Maybe String
    , stampTab : Maybe String
    , dieHalf : Float
    }


{-| The piece walking a picked path before the move is applied: `index` is
the node of `path` it stands on.
-}
type alias WalkAnim =
    { dest : Int, path : List Int, index : Int }


type Msg
    = Play Move
    | RollSettled
    | DragStart Float Float
    | DragMove Float Float
    | DragEnd Float Float
    | DragCancel
    | Resized Int Int
    | Remeasured Int Int
    | Launch
    | Landed
    | Arrived Int
    | ClearEarly
    | ClearDrop
    | ToggleMute
    | FlipDone
    | WalkTick
    | EnterFly
    | EnterSail
    | ExitSail
    | SailTo Int
    | Admire Int
    | AdmireDone Int
    | ChooseTheme String
    | ChooseScale Int
    | NewMap Int
    | NewGame
    | ExitFly
    | PlaySfx (List String)
    | Reload
    | RevealPostcard
    | PostcardLoaded
    | PostcardFailed
    | DismissPostcard
    | OpenStamp String
    | FocusStamp String
    | StepAlbum Int
    | CloseAlbum
    | ClearFresh String
    | NoOp


{-| `scale` is the remembered map scale in half-steps (see `validScale`);
`postcards` the landscape postcard files the build found (paths relative to
the site root, see `vite.config.js` and `Theme.postcardFor`); `albums` the
stored stamp albums, one per theme (`json` as `Postcard.encodeAlbum` wrote
it, unchecked: see `albumsFrom`).
-}
type alias Flags =
    { seed : Int, width : Float, height : Float, muted : Bool, theme : String, scale : Int, postcards : List String, albums : List { theme : String, json : String } }


{-| Audio cues for `src/audio.js`: `kind` is "sfx", "music" or "mute"; `id`
is a sound id (a file name in `static/audio/` without `.ogg`), or "on"/"off"
for "mute".
-}
port audio : { kind : String, id : String } -> Cmd msg


{-| Preferences for `src/main.js` to remember in localStorage; `key` "scale"
saves the map scale (half-steps as a string); `key` "album-<theme>" saves
that theme's stamp album (`Postcard.encodeAlbum`).
-}
port storePref : { key : String, value : String } -> Cmd msg


main : Program Flags Model Msg
main =
    Browser.element
        { init =
            \flags ->
                ( initModel flags
                , audio { kind = "music", id = musicFor (Theme.byName flags.theme) (Game.initAt (validScale flags.scale) flags.seed) }
                )
        , update = updateWithSound
        , view = view
        , subscriptions = \_ -> Browser.Events.onResize Resized
        }


initModel : Flags -> Model
initModel flags =
    let
        game =
            Game.initAt (validScale flags.scale) flags.seed
    in
    withCaches
        (placeSpots
            { game = game
            , theme = Theme.byName flags.theme
            , themeChosen = False
            , mapScale = validScale flags.scale
            , admired = Nothing
            , postcards = Postcard.newDeck flags.seed
            , shippedPostcards = flags.postcards
            , albums = albumsFrom flags.albums
            , viewing = Nothing
            , freshStamp = Nothing
            , stampFocus = Nothing
            , rolling = False
            , throws = 0
            , drag = Nothing
            , dieAt = Nothing
            , width = flags.width
            , height = flags.height
            , restSpot = ( 0, 0 )
            , compass = ( 0, 0 )
            , decorations = { monster = ( 0, 0 ), sketch = ( 0, 0 ) }
            , keepClear = []
            , flight = Nothing
            , moving = 0
            , facingLeft = False
            , earlyEnd = Nothing
            , moneyDrop = Nothing
            , muted = flags.muted
            , flipping = Nothing
            , pendingCoin = Nothing
            , walkAnim = Nothing
            , flyMode = False
            , sailMode = False

            -- (brought up to date by `withCaches`)
            , board = View.Map.boardFor (View.Map.layout flags.width flags.height) game.map
            , options = Game.optionsFor game
            , boardRender =
                { board = View.Map.boardFor (View.Map.layout flags.width flags.height) game.map
                , game = game
                , options = Game.optionsFor game
                , busy = False
                , flight = Nothing
                , compass = ( 0, 0 )
                , moving = False
                , facingLeft = False
                , earlyEnd = Nothing
                , moneyDrop = Nothing
                , flipping = Nothing
                , decorations = { monster = ( 0, 0 ), sketch = ( 0, 0 ) }
                , theme = Theme.byName flags.theme
                , flyMode = False
                , sailMode = False
                , admired = Nothing
                , walking = Nothing
                , album = []
                , stamps = []
                , freshStamp = Nothing
                , stampTab = Nothing
                , dieHalf = 0
                }
            }
        )


{-| The stored stamp albums by theme name; an album that is not valid JSON
of slugs is left out (`Postcard.decodeAlbum`), and so is an unknown theme.
-}
albumsFrom : List { theme : String, json : String } -> Dict.Dict String (List Postcard.Event)
albumsFrom stored =
    stored
        |> List.filter (\a -> List.any (\t -> t.name == a.theme) Theme.all)
        |> List.filterMap (\a -> Postcard.decodeAlbum a.json |> Maybe.map (Tuple.pair a.theme))
        |> Dict.fromList


{-| The active theme's stamp album, in the order the stamps were earned.
-}
albumOf : Model -> List Postcard.Event
albumOf model =
    Dict.get model.theme.name model.albums |> Maybe.withDefault []


{-| Whether a stamp can be opened now: nothing rolls, walks, flies or flips,
and no earned card is open or waiting.
-}
canOpenStamp : Model -> Bool
canOpenStamp model =
    not (inputLocked model)
        && (model.flipping == Nothing)
        && (model.postcards.showing == Nothing)
        && List.isEmpty model.postcards.queue


{-| The stamp a key on a focused stamp moves the focus to: the arrows step
(wrapping round), Home and End jump to the ends.
-}
stampKey : List Postcard.Event -> String -> String -> Maybe Msg
stampKey album id key =
    let
        go by =
            Postcard.fromSlug id
                |> Maybe.andThen (Postcard.stepAlbum by album)
                |> Maybe.map (Postcard.slug >> FocusStamp)
    in
    case key of
        "ArrowRight" ->
            go 1

        "ArrowDown" ->
            go 1

        "ArrowLeft" ->
            go -1

        "ArrowUp" ->
            go -1

        "Home" ->
            List.head album |> Maybe.map (Postcard.slug >> FocusStamp)

        "End" ->
            List.reverse album |> List.head |> Maybe.map (Postcard.slug >> FocusStamp)

        _ ->
            Nothing


{-| Id of a stamp on the border (`View.Map.viewStamps`).
-}
stampId : Postcard.Event -> String
stampId event =
    "stamp-" ++ Postcard.slug event


{-| Id of the album viewer's card (it takes the focus).
-}
albumCloseId : String
albumCloseId =
    "album-close"


focusId : String -> Cmd Msg
focusId id =
    Browser.Dom.focus id |> Task.attempt (always NoOp)


{-| Bring the cached board geometry and move options up to date with the
model. Cheap when nothing changed (see `View.Map.syncBoard` and
`Game.syncOptions`), so `update` runs it after every message but the drag.
The view reads both from the model, so they keep their reference between
frames and the lazy parts of the board are not redrawn.
-}
withCaches : Model -> Model
withCaches model =
    let
        synced =
            { model
                | board = View.Map.syncBoard (mapLayout model) model.game.map model.board
                , options = Game.syncOptions model.game model.options
            }

        album =
            albumOf synced
    in
    { synced
        | boardRender =
            { board = synced.board
            , game = displayGame synced
            , options = synced.options
            , busy = inputLocked synced
            , flight = synced.flight
            , compass = synced.compass
            , moving = synced.moving > 0
            , facingLeft = synced.facingLeft
            , earlyEnd = synced.earlyEnd
            , moneyDrop = synced.moneyDrop
            , flipping = synced.flipping
            , decorations = synced.decorations
            , theme = synced.theme
            , flyMode = synced.flyMode
            , sailMode = synced.sailMode
            , admired = Maybe.map Tuple.first synced.admired
            , walking = Maybe.map (\a -> ( a.path, a.index )) synced.walkAnim
            , album = album
            , stamps = List.map (stampView synced) album
            , freshStamp = Maybe.map Postcard.slug synced.freshStamp
            , stampTab = Maybe.map Postcard.slug synced.stampFocus
            , dieHalf = dieHalfOf synced
            }
    }


{-| The die's size in CSS pixels for a `width` x `height` viewport: 108px
(6.75rem) on phones and larger screens, and smaller on short or narrow ones
(30% of the shorter side, never under 56px), so it always fits the screen.
-}
dieSize : Float -> Float -> Float
dieSize width height =
    clamp 56 108 (0.3 * min width height)


{-| Half the die's size for the model's current viewport, in CSS pixels.
-}
dieHalfOf : Model -> Float
dieHalfOf model =
    dieSize model.width model.height / 2


{-| Show a collected coin enlarged for `View.Map.admireMs`.
-}
admireCoin : Int -> Model -> ( Model, Cmd Msg )
admireCoin id model =
    let
        tick =
            Maybe.map Tuple.second model.admired |> Maybe.withDefault 0 |> (+) 1
    in
    ( { model | admired = Just ( id, tick ) }
    , Process.sleep (toFloat View.Map.admireMs) |> Task.perform (always (AdmireDone tick))
    )


{-| One step of the walk animation.
-}
nextTick : Cmd Msg
nextTick =
    Process.sleep 380 |> Task.perform (always WalkTick)


destOf : Move -> Int
destOf move =
    case move of
        WalkTo dest ->
            dest

        _ ->
            -1


{-| Seconds of the die tumble, in milliseconds (matches dice.css).
-}
rollMillis : Float
rollMillis =
    800


mapLayout : Model -> Layout
mapLayout model =
    let
        lay =
            View.Map.layout model.width model.height
    in
    { lay | artDir = model.theme.artDir }


{-| Find free sea spots for the compass rose (top right), the resting die
(bottom left, within thumb reach; the tilted cube looks ~22px wider than its
box) and the two sea decorations.
-}
placeSpots : Model -> Model
placeSpots model =
    let
        lay =
            mapLayout model

        spot avoid radiusUnits prefer =
            View.Map.freeSpot lay model.game.map avoid (radiusUnits * lay.scale) prefer

        compass =
            spot [] 70 ( model.width, 0 )

        -- the mute icon in the top-left corner (30px in)
        muteButton =
            ( lay.viewBox.x + 30 / lay.scale, lay.viewBox.y + 30 / lay.scale )

        rest =
            View.Map.freeSpot lay model.game.map [ compass, muteButton ] (dieHalfOf model + 22) ( 0, model.height )

        monster =
            spot [ compass, muteButton, rest ] 58 ( model.width * 0.75, model.height * 0.7 )

        sketch =
            spot [ compass, muteButton, rest, monster ] 45 ( model.width * 0.3, model.height * 0.3 )
    in
    { model
        | compass = compass
        , restSpot = View.Map.toPixels lay rest
        , decorations = { monster = monster, sketch = sketch }
        , keepClear = [ compass, muteButton, monster, sketch ]
    }


{-| What throwing the die does now, if anything: roll for a walk, roll to
escape a trap, take the free sail when it is the only way on, or wait out a
skipped turn.
-}
dieMove : Game.Model -> Maybe Move
dieMove g =
    dieMoveWith g (Game.moveOptions g)


{-| `dieMove`, given the game's `Game.moveOptions` (cached in the model).
-}
dieMoveWith : Game.Model -> List Move -> Maybe Move
dieMoveWith g options =
    if g.phase /= Planning then
        Nothing

    else
        case List.filter (\m -> List.member m options) [ Throw, RollToEscape, SailFree ] of
            first :: _ ->
                Just first

            [] ->
                if List.member EndTurn options then
                    Just EndTurn

                else
                    Nothing


{-| What tapping a map node does now: a highlighted destination walks its
whole path, an air-linked port flies there.
-}
tapMove : Game.Model -> Int -> Maybe Move
tapMove g id =
    tapMoveWith (Game.moveOptions g) id


{-| `tapMove`, given the game's `Game.moveOptions` (cached in the model). The
view builds every tap target's message up front, so this runs for each
target on every view.
-}
tapMoveWith : List Move -> Int -> Maybe Move
tapMoveWith options id =
    List.filter (\m -> List.member m options) [ WalkTo id, Fly id ] |> List.head


{-| The game state as the board should draw it: while a newly turned coin is
waiting for its postcard to close (`pendingCoin`), keep that coin face-down
on its port, out of the border slots, and hold the purse and treasure-goal
highlight so the board does not spoil the reveal before the postcard closes.
-}
displayGame : Model -> Game.Model
displayGame model =
    case model.pendingCoin of
        Just pending ->
            let
                g =
                    model.game
            in
            { g
                | turned = Dict.remove pending.id g.turned
                , stones = Dict.insert pending.id pending.stone g.stones
                , collected = List.filter ((/=) pending.id) g.collected
                , money = pending.moneyBefore
                , hasTreasure = pending.hadTreasure
            }

        Nothing ->
            model.game


{-| True while a move animation is running or a turned coin is waiting for its
postcard to open and close (blocks starting another move, without blocking
`RevealPostcard` itself).
-}
inputLocked : Model -> Bool
inputLocked model =
    busy model || model.pendingCoin /= Nothing


busy : Model -> Bool
busy model =
    model.rolling || model.flight /= Nothing || model.walkAnim /= Nothing


isWalking : Game.Model -> Bool
isWalking g =
    case g.phase of
        Walking _ ->
            True

        _ ->
            False


dieCentre : Model -> ( Float, Float )
dieCentre model =
    Maybe.withDefault model.restSpot model.dieAt


{-| `update`, plus the sound effects and music the change calls for.
-}
updateWithSound : Msg -> Model -> ( Model, Cmd Msg )
updateWithSound msg model =
    let
        ( next, cmd ) =
            update msg model

        sounds =
            soundsFor model next

        -- a coin was turned: its sounds wait for the reveal in the coin show
        coinTurned =
            List.length next.game.collected > List.length model.game.collected

        ( now, atReveal ) =
            if coinTurned then
                List.partition (\id -> id == next.theme.sfx.diceRoll || id == next.theme.sfx.balloon) sounds

            else
                ( sounds, [] )

        delayed =
            if List.isEmpty atReveal || next.pendingCoin /= Nothing then
                Cmd.none

            else
                Process.sleep (toFloat View.Map.coinRevealMs) |> Task.perform (always (PlaySfx atReveal))

        music =
            if musicFor next.theme (displayGame next) /= musicFor model.theme (displayGame model) then
                [ { kind = "music", id = musicFor next.theme (displayGame next) } ]

            else
                []
    in
    ( next, Cmd.batch (cmd :: delayed :: List.map audio (List.map (\id -> { kind = "sfx", id = id }) now ++ music)) )


{-| Sound effects for a change of the model: the die roll, the coin flip at
the end of a move (once per walk, played at the reveal of the coin show), the
balloon, money gained, the pirates, the treasure and the win.
-}
soundsFor : Model -> Model -> List String
soundsFor before after =
    let
        g0 =
            before.game

        g1 =
            after.game

        newest =
            if List.length g1.collected > List.length g0.collected then
                List.head g1.collected |> Maybe.andThen (\id -> Dict.get id g1.turned)

            else
                Nothing

        when cond id =
            if cond then
                [ id ]

            else
                []

        theme =
            after.theme
    in
    List.concat
        [ when (after.throws > before.throws) theme.sfx.diceRoll
        , when (after.flight /= Nothing && before.flight == Nothing) theme.sfx.balloon
        , when (newest /= Nothing) theme.sfx.coinFlip
        , when (newest == Just Pirates) theme.sfx.pirates
        , when (newest == Just Treasure || (Game.isWon g1 && not (Game.isWon g0))) theme.sfx.winFanfare
        , when (g1.money > g0.money) theme.sfx.coinGain
        ]


{-| The music loop for a game state: the tavern tune when the game is over,
Shenandoah while carrying the treasure home, the storm tune when broke or in
the last rounds, otherwise the voyage.
-}
musicFor : Theme -> Game.Model -> String
musicFor theme g =
    if Game.isGameOver g then
        theme.music.menu

    else if g.hasTreasure then
        theme.music.treasureNear

    else if g.money == 0 || g.turn > Game.maxTurns - 15 then
        theme.music.tension

    else
        theme.music.mainLoop


update : Msg -> Model -> ( Model, Cmd Msg )
update msg model =
    -- any move or die drag leaves fly mode and sail mode
    case msg of
        Play _ ->
            updateModel msg { model | flyMode = False, sailMode = False } |> Tuple.mapFirst withCaches

        DragStart _ _ ->
            updateModel msg { model | flyMode = False, sailMode = False } |> Tuple.mapFirst withCaches

        DragMove _ _ ->
            -- every pointer move: it only moves the die, so the caches stay valid
            updateModel msg model

        _ ->
            updateModel msg model |> Tuple.mapFirst withCaches


updateModel : Msg -> Model -> ( Model, Cmd Msg )
updateModel msg model =
    case msg of
        ChooseTheme name ->
            -- a theme chosen before the first throw starts a fresh map
            ( { model | theme = Theme.byName name, themeChosen = True, viewing = Nothing, freshStamp = Nothing, flyMode = False, sailMode = False }
            , Cmd.batch
                [ audio { kind = "theme", id = name }
                , Random.generate NewMap (Random.int 1 2147483646)
                ]
            )

        ChooseScale half ->
            -- a new scale starts a fresh map at once; picking the scale that
            -- is already on changes nothing
            if validScale half == model.mapScale then
                ( model, focusScale model.mapScale )

            else
                ( { model | mapScale = validScale half, flyMode = False, sailMode = False }
                , Cmd.batch
                    [ storePref { key = "scale", value = String.fromInt (validScale half) }
                    , Random.generate NewMap (Random.int 1 2147483646)
                    , focusScale (validScale half)
                    ]
                )

        NewMap seed ->
            -- (the stamp album is kept: it lasts across games)
            ( placeSpots { model | game = Game.initAt model.mapScale seed, dieAt = Nothing, postcards = Postcard.newDeck seed, viewing = Nothing, flyMode = False, sailMode = False, flipping = Nothing, pendingCoin = Nothing, moneyDrop = Nothing }, Cmd.none )

        NewGame ->
            ( { model | flyMode = False, sailMode = False }, Random.generate NewMap (Random.int 1 2147483646) )

        Admire id ->
            case model.admired of
                Just ( shown, _ ) ->
                    if shown == id then
                        -- tapping it again puts it straight back
                        ( { model | admired = Nothing }, Cmd.none )

                    else
                        admireCoin id model

                Nothing ->
                    admireCoin id model

        AdmireDone tick ->
            if Maybe.map Tuple.second model.admired == Just tick then
                ( { model | admired = Nothing }, Cmd.none )

            else
                ( model, Cmd.none )

        EnterFly ->
            ( { model | flyMode = not (inputLocked model) && not model.flyMode, sailMode = False }, Cmd.none )

        EnterSail ->
            ( { model | sailMode = not (inputLocked model) && not model.sailMode, flyMode = False }, Cmd.none )

        ExitSail ->
            ( { model | sailMode = False }, Cmd.none )

        ExitFly ->
            ( { model | flyMode = False, sailMode = False }, Cmd.none )

        SailTo dest ->
            if inputLocked model || not (List.member Game.SailFree model.options.moves) then
                ( model, Cmd.none )

            else
                let
                    sailing =
                        Game.applyMove Game.SailFree model.game
                in
                case Game.destinationPath sailing dest of
                    Just path ->
                        ( { model
                            | game = sailing
                            , sailMode = False
                            , walkAnim = Just { dest = dest, path = path, index = 0 }
                          }
                        , nextTick
                        )

                    Nothing ->
                        ( { model | sailMode = False }, Cmd.none )

        Play move ->
            if inputLocked model then
                ( model, Cmd.none )

            else
                case ( move, Game.destinationPath model.game (destOf move) ) of
                    ( WalkTo dest, Just path ) ->
                        -- walk the picked path node by node, then apply the move
                        ( { model | walkAnim = Just { dest = dest, path = path, index = 0 } }, nextTick )

                    _ ->
                        play move model

        PlaySfx ids ->
            ( model, Cmd.batch (List.map (\id -> audio { kind = "sfx", id = id }) ids) )

        WalkTick ->
            case model.walkAnim of
                Just anim ->
                    let
                        index =
                            anim.index + 1

                        lay =
                            mapLayout model

                        x i =
                            List.drop i anim.path
                                |> List.head
                                |> Maybe.andThen (View.Map.nodePoint lay model.game.map)
                                |> Maybe.map Tuple.first
                                |> Maybe.withDefault 0

                        dx =
                            x index - x anim.index

                        facing =
                            if dx < 0 then
                                True

                            else if dx > 0 then
                                False

                            else
                                model.facingLeft

                        stepped =
                            { model | facingLeft = facing, moving = model.moving + 1 }
                    in
                    if index >= List.length anim.path - 1 then
                        play (WalkTo anim.dest) { stepped | walkAnim = Nothing }

                    else
                        ( { stepped | walkAnim = Just { anim | index = index } }, nextTick )

                Nothing ->
                    ( model, Cmd.none )

        RollSettled ->
            ( { model | rolling = False }, Cmd.none )

        DragStart x y ->
            if inputLocked model then
                ( model, Cmd.none )

            else
                let
                    ( cx, cy ) =
                        dieCentre model
                in
                ( { model | drag = Just { startX = x, startY = y, grabX = x - cx, grabY = y - cy } }, Cmd.none )

        DragMove x y ->
            case model.drag of
                Just d ->
                    ( { model | dieAt = Just (clampToScreen model ( x - d.grabX, y - d.grabY )) }, Cmd.none )

                Nothing ->
                    ( model, Cmd.none )

        DragEnd x y ->
            case model.drag of
                Just d ->
                    let
                        released =
                            { model
                                | drag = Nothing
                                , dieAt = Just (clampToScreen model ( x - d.grabX, y - d.grabY ))
                            }
                    in
                    -- Every release throws: a press that did not move is a click or
                    -- tap, and a drag released at or past the edge of the screen
                    -- rolls from the clamped spot instead of being dropped silently.
                    case dieMove model.game of
                        Just move ->
                            -- the die rolls in place where it was released
                            play move released

                        Nothing ->
                            ( released, Cmd.none )

                Nothing ->
                    ( model, Cmd.none )

        DragCancel ->
            ( { model | drag = Nothing }, Cmd.none )

        Resized w h ->
            let
                -- keep the die on the same spot of the board, whatever the turn
                dieOnBoard =
                    Maybe.map (View.Map.pixelToBoard (mapLayout model)) model.dieAt

                resized =
                    placeSpots { model | width = toFloat w, height = toFloat h }

                newLay =
                    mapLayout resized
            in
            ( { resized | dieAt = Maybe.map (View.Map.boardToPixel newLay >> clampToScreen resized) dieOnBoard, drag = Nothing }
            , -- some mobile browsers settle their size a moment after a turn
              if toFloat w /= model.width || toFloat h /= model.height then
                Process.sleep 350 |> Task.andThen (\_ -> Browser.Dom.getViewport) |> Task.perform (\v -> Remeasured (round v.viewport.width) (round v.viewport.height))

              else
                Cmd.none
            )

        Remeasured w h ->
            if toFloat w /= model.width || toFloat h /= model.height then
                updateModel (Resized w h) model

            else
                ( model, Cmd.none )

        Launch ->
            ( { model | flight = Maybe.map (\f -> { f | launched = True }) model.flight }, Cmd.none )

        Landed ->
            ( { model | flight = Nothing }, Cmd.none )

        FlipDone ->
            ( { model | flipping = Nothing }, Cmd.none )

        ToggleMute ->
            ( { model | muted = not model.muted }
            , audio
                { kind = "mute"
                , id =
                    if model.muted then
                        "off"

                    else
                        "on"
                }
            )

        ClearDrop ->
            ( { model | moneyDrop = Nothing }, Cmd.none )

        ClearEarly ->
            ( { model | earlyEnd = Nothing }, Cmd.none )

        Arrived tick ->
            if tick == model.moving then
                ( { model | moving = 0 }, Cmd.none )

            else
                ( model, Cmd.none )

        Reload ->
            ( model, Browser.Navigation.reload )

        RevealPostcard ->
            if model.postcards.showing == Nothing && (busy model || model.flipping /= Nothing || model.viewing /= Nothing) then
                -- a later move is still rolling, walking or showing its coin,
                -- or the album is open: the card waits in the queue
                ( model, Process.sleep 400 |> Task.perform (always RevealPostcard) )

            else
                ( { model | postcards = Postcard.reveal model.postcards }, Cmd.none )

        PostcardLoaded ->
            -- the picture is in: show the card and focus its close control
            ( { model | postcards = Postcard.loaded model.postcards }
            , if model.postcards.showing /= Nothing && not model.postcards.ready then
                Browser.Dom.focus postcardCloseId |> Task.attempt (always NoOp)

              else
                Cmd.none
            )

        PostcardFailed ->
            -- an alternative falls back to the primary picture once; else skip
            releasePendingCoin { model | postcards = Postcard.failed model.postcards }

        DismissPostcard ->
            let
                before =
                    albumOf model

                ( deck, album ) =
                    Postcard.close before model.postcards

                withAlbum =
                    case List.reverse album |> List.head of
                        Just earned ->
                            if album /= before then
                                -- a new stamp: it flies in from the card, and is saved
                                ( { model
                                    | postcards = deck
                                    , albums = Dict.insert model.theme.name album model.albums
                                    , freshStamp = Just earned
                                  }
                                , Cmd.batch
                                    [ storePref { key = "album-" ++ model.theme.name, value = Postcard.encodeAlbum album }
                                    , Process.sleep 800 |> Task.perform (always (ClearFresh (Postcard.slug earned)))
                                    ]
                                )

                            else
                                ( { model | postcards = deck }, Cmd.none )

                        Nothing ->
                            ( { model | postcards = deck }, Cmd.none )

                ( next, releaseCmd ) =
                    releasePendingCoin (Tuple.first withAlbum)
            in
            ( next, Cmd.batch [ Tuple.second withAlbum, releaseCmd ] )

        OpenStamp id ->
            case Postcard.fromSlug id of
                Just event ->
                    if canOpenStamp model && List.member event (albumOf model) then
                        ( { model | viewing = Just event, stampFocus = Just event, admired = Nothing }, focusId albumCloseId )

                    else
                        ( model, Cmd.none )

                Nothing ->
                    ( model, Cmd.none )

        FocusStamp id ->
            ( { model | stampFocus = Postcard.fromSlug id }, focusId ("stamp-" ++ id) )

        StepAlbum by ->
            case model.viewing |> Maybe.andThen (Postcard.stepAlbum by (albumOf model)) of
                Just event ->
                    ( { model | viewing = Just event, stampFocus = Just event }, Cmd.none )

                Nothing ->
                    ( model, Cmd.none )

        CloseAlbum ->
            ( { model | viewing = Nothing }
            , case model.viewing of
                Just event ->
                    focusId (stampId event)

                Nothing ->
                    Cmd.none
            )

        ClearFresh id ->
            if Maybe.map Postcard.slug model.freshStamp == Just id then
                ( { model | freshStamp = Nothing }, Cmd.none )

            else
                ( model, Cmd.none )

        NoOp ->
            ( model, Cmd.none )


clampToScreen : Model -> ( Float, Float ) -> ( Float, Float )
clampToScreen model ( x, y ) =
    let
        half =
            dieHalfOf model
    in
    ( clamp half (max half (model.width - half)) x
    , clamp half (max half (model.height - half)) y
    )


{-| The coin-reveal portion of `soundsFor` (everything except the immediate
die-roll and balloon sounds).
-}
coinRevealSfx : Model -> Model -> List String
coinRevealSfx before after =
    soundsFor before after
        |> List.filter (\id -> id /= after.theme.sfx.diceRoll && id /= after.theme.sfx.balloon)


{-| If a turned coin was waiting for this move's postcard(s) and no postcard
is open or queued any more, start its flip animation, reveal sounds, and
purse drop now.
-}
releasePendingCoin : Model -> ( Model, Cmd Msg )
releasePendingCoin model =
    case ( model.pendingCoin, model.postcards.showing, model.postcards.queue ) of
        ( Just pending, Nothing, [] ) ->
            let
                sfxCmd =
                    if List.isEmpty pending.sfx then
                        Cmd.none

                    else
                        Process.sleep (toFloat View.Map.coinRevealMs)
                            |> Task.perform (always (PlaySfx pending.sfx))

                dropCmd =
                    if pending.moneyDrop /= Nothing then
                        Process.sleep 900 |> Task.perform (always ClearDrop)

                    else
                        Cmd.none
            in
            ( { model
                | pendingCoin = Nothing
                , flipping = Just pending.id
                , moneyDrop = pending.moneyDrop
              }
            , Cmd.batch
                [ Process.sleep (toFloat View.Map.coinShowMs) |> Task.perform (always FlipDone)
                , sfxCmd
                , dropCmd
                ]
            )

        _ ->
            ( model, Cmd.none )


{-| Apply a move; remember the purse before a loss so the lost coins can fly
off the pile, and mark a just-turned coin for its flip animation (or hold the
coin reveal until this move's event postcard(s) close).
-}
play : Move -> Model -> ( Model, Cmd Msg )
play move model =
    let
        ( after, cmd ) =
            playMove move model

        coinTurned =
            List.length after.game.collected > List.length model.game.collected

        turnedPair =
            if coinTurned then
                List.head after.game.collected
                    |> Maybe.andThen (\id -> Dict.get id after.game.turned |> Maybe.map (Tuple.pair id))

            else
                Nothing

        drop =
            if after.game.money < model.game.money then
                Just model.game.money

            else
                Nothing

        ( carded, cardCmd, hasNewCard ) =
            queuePostcards model after coinTurned after
    in
    case ( turnedPair, hasNewCard ) of
        ( Just ( id, stone ), True ) ->
            -- Show the event postcard(s) before flipping and applying the visible coin reveal
            ( { carded
                | pendingCoin =
                    Just
                        { id = id
                        , stone = stone
                        , moneyBefore = model.game.money
                        , hadTreasure = model.game.hasTreasure
                        , moneyDrop = drop
                        , sfx = coinRevealSfx model after
                        }
              }
            , Cmd.batch [ cmd, cardCmd ]
            )

        _ ->
            let
                -- a coin was just turned with no new postcard: show its flip and flight immediately
                ( flipped, flipCmd ) =
                    if coinTurned then
                        ( { carded | flipping = List.head after.game.collected }
                        , Process.sleep (toFloat View.Map.coinShowMs) |> Task.perform (always FlipDone)
                        )

                    else
                        ( carded, Cmd.none )
            in
            if drop /= Nothing then
                ( { flipped | moneyDrop = drop }
                , Cmd.batch [ cmd, flipCmd, cardCmd, Process.sleep 900 |> Task.perform (always ClearDrop) ]
                )

            else
                ( flipped, Cmd.batch [ cmd, flipCmd, cardCmd ] )


{-| Queue the postcards of a move (`Postcard.forMove`; each card once a
game; only events whose landscape card ships in this theme, with one of its
pictures picked at random, see `Theme.postcardVariants`) and open the first
after a short beat for the move's motion (or immediately after walk/flight if
a coin is waiting behind the card). A card does not open in the middle of a
later move's roll, walk or coin (see `RevealPostcard`).
-}
queuePostcards : Model -> Model -> Bool -> Model -> ( Model, Cmd Msg, Bool )
queuePostcards before after coinTurned model =
    let
        deck =
            Postcard.add (Theme.postcardVariants model.shippedPostcards model.theme)
                (Postcard.forMove before.game after.game)
                model.postcards

        hasNewCard =
            List.length deck.queue > List.length model.postcards.queue

        delay =
            if after.flight /= Nothing then
                1400

            else if after.rolling then
                round rollMillis + 200

            else if coinTurned then
                400

            else
                500
    in
    if hasNewCard then
        ( { model | postcards = deck }, Process.sleep (toFloat delay) |> Task.perform (always RevealPostcard), True )

    else
        ( { model | postcards = deck }, Cmd.none, False )


{-| Id of the open postcard's close control (it takes the focus).
-}
postcardCloseId : String
postcardCloseId =
    "postcard-close"


{-| Apply a move, then animate the piece if it moved: face the direction of
travel and run the walk cycle for one step.
-}
playMove : Move -> Model -> ( Model, Cmd Msg )
playMove move model =
    let
        ( after, cmd ) =
            applyPlay move model
    in
    if after.game.position == model.game.position then
        ( after, cmd )

    else
        let
            lay =
                mapLayout model

            x id =
                View.Map.nodePoint lay model.game.map id |> Maybe.map Tuple.first |> Maybe.withDefault 0

            dx =
                x after.game.position - x model.game.position

            tick =
                model.moving + 1
        in
        ( { after
            | moving = tick
            , facingLeft =
                if destOf move >= 0 then
                    -- a walked path already faced each of its steps
                    model.facingLeft

                else if dx < 0 then
                    True

                else if dx > 0 then
                    False

                else
                    model.facingLeft
          }
        , Cmd.batch [ cmd, Process.sleep 450 |> Task.perform (always (Arrived tick)) ]
        )


applyPlay : Move -> Model -> ( Model, Cmd Msg )
applyPlay move model =
    case Game.tryMove move model.game of
        Err _ ->
            ( model, Cmd.none )

        Ok next ->
            if Just move == dieMove model.game then
                -- the die rolls in place where it was released
                ( { model
                    | game = next
                    , rolling = True
                    , throws = model.throws + 1
                  }
                , Process.sleep rollMillis |> Task.perform (always RollSettled)
                )

            else
                let
                    -- the walk (or flight) is over: the die slides home
                    settled =
                        { model | game = next }
                in
                case move of
                    Fly id ->
                        ( { settled | flight = Just { from = model.game.position, to = id, launched = False } }
                        , Cmd.batch
                            [ Process.sleep 40 |> Task.perform (always Launch)
                            , Process.sleep 1300 |> Task.perform (always Landed)
                            ]
                        )

                    WalkTo id ->
                        case ( model.game.phase, Game.destinationPath model.game id ) of
                            ( Walking w, Just path ) ->
                                if w.roll /= Nothing && List.length path - 1 < w.remaining then
                                    -- a blocked route: the walk could not use every step
                                    ( { settled | earlyEnd = Just id }, Process.sleep 1500 |> Task.perform (always ClearEarly) )

                                else
                                    ( settled, Cmd.none )

                            _ ->
                                ( settled, Cmd.none )

                    _ ->
                        ( settled, Cmd.none )



-- VIEW


mapConfigOf : BoardRender -> View.Map.Config Msg
mapConfigOf r =
    let
        onTap id =
            if r.sailMode && List.member id r.options.sailTargets then
                SailTo id

            else
                case tapMoveWith r.options.moves id of
                    Just move ->
                        Play move

                    Nothing ->
                        NoOp
    in
    { board = r.board
    , game = r.game
    , options = r.options.moves
    , seaCosts = r.options.seaCosts
    , sailTargets = r.options.sailTargets
    , busy = r.busy
    , flight = r.flight
    , compass = r.compass
    , moving = r.moving
    , facingLeft = r.facingLeft
    , earlyEnd = r.earlyEnd
    , moneyDrop = r.moneyDrop
    , flipping = r.flipping
    , decorations = r.decorations
    , craft = { art = r.theme.craftArt, flight = r.theme.craftFlight, bob = r.theme.craftBob }
    , themeArt = { seaDecorations = r.theme.seaDecorations, coinBack = r.theme.coinBack, coinFace = Theme.coinFace r.theme }
    , flyMode = r.flyMode
    , sailMode = r.sailMode
    , admired = r.admired
    , onSlot = Admire
    , onCraft = EnterFly
    , onSail = EnterSail
    , onBackdrop = ExitFly
    , walking = r.walking
    , onTap = onTap
    , stamps = r.stamps
    , freshStamp = r.freshStamp
    , stampTab = r.stampTab
    , dieHalf = r.dieHalf
    , onStamp = OpenStamp
    , onStampKey = stampKey r.album
    }


viewMap : BoardRender -> Html Msg
viewMap r =
    View.Map.view (mapConfigOf r)


viewCoinLayer : BoardRender -> Html Msg
viewCoinLayer r =
    View.Map.coinLayer (mapConfigOf r)


view : Model -> Html Msg
view model =
    let
        g =
            model.game

        album =
            model.boardRender.album
    in
    div
        [ class ("app " ++ model.theme.className)
        , attribute "data-state"
            (debugState g
                ++ (" postcard=" ++ (Maybe.map (.event >> Postcard.slug) model.postcards.showing |> Maybe.withDefault "none"))
                ++ (" album=" ++ String.fromInt (List.length album))
                ++ (" viewing=" ++ (Maybe.map Postcard.slug model.viewing |> Maybe.withDefault "none"))
            )
        ]
        [ Html.Lazy.lazy viewMap model.boardRender
        , viewDie model
        , Html.Lazy.lazy viewCoinLayer model.boardRender
        , -- (lazy: the menus and the end screen change rarely, the die on
          -- every pointer move)
          Html.Lazy.lazy viewMute model.muted
        , Html.Lazy.lazy2 viewChooser (not (model.themeChosen || model.throws > 0 || Game.isGameOver g)) model.theme.name
        , Html.Lazy.lazy3 viewPortraitMenu model.theme.name model.muted model.mapScale
        , Html.Lazy.lazy2 viewBanner model.theme g
        , Html.Lazy.lazy viewPostcard model.postcards
        , Html.Lazy.lazy4 viewAlbum model.shippedPostcards model.theme album model.viewing
        ]


{-| An invisible summary of the game state, for automated browser checks
(e.g. "planning skip=2 trap=none").
-}
debugState : Game.Model -> String
debugState g =
    String.join " "
        [ case g.phase of
            Planning ->
                "planning"

            Walking _ ->
                "walking"

            Won ->
                "won"

            Lost ->
                "lost"
        , "skip=" ++ String.fromInt g.skipTurns
        , "trap="
            ++ (case g.trap of
                    Just Game.Marooned ->
                        "marooned"

                    Just Game.InSwamp ->
                        "swamp"

                    Nothing ->
                        "none"
               )
        ]


{-| Before the first throw: pick the theme with big coin-back buttons
(no text) over a darkened map; the current one is highlighted. Choosing
starts a new map and removes the chooser (so does throwing the die).
-}
viewChooser : Bool -> String -> Html Msg
viewChooser shown themeName =
    if not shown then
        text ""

    else
        div [ class "chooser-layer" ]
            [ div [ class "chooser__shade" ] []
            , viewChooserButtons themeName
            ]


viewChooserButtons : String -> Html Msg
viewChooserButtons themeName =
    div [ class "chooser" ]
        (List.map
            (\( t, label ) ->
                Html.button
                    [ class
                        (if t.name == themeName then
                            "chooser__opt chooser__opt--active"

                         else
                            "chooser__opt"
                        )
                    , onClick (ChooseTheme t.name)
                    , attribute "aria-label" label
                    , attribute "aria-pressed"
                        (if t.name == themeName then
                            "true"

                         else
                            "false"
                        )
                    ]
                    [ img [ class "chooser__coin", src ("art/" ++ t.menuCoin), alt "" ] [] ]
            )
            themeChoices
        )


{-| The map themes with their Finnish labels (shared by the chooser and the
portrait menu).
-}
themeChoices : List ( Theme, String )
themeChoices =
    [ ( Theme.pirate, "Merirosvokartta" ), ( Theme.moon, "Kuukartta" ), ( Theme.christmas, "Joulusaari" ), ( Theme.jungle, "Viidakkosaari" ), ( Theme.martian, "Marsin kartta" ), ( Theme.subnautical, "Vedenalainen kartta" ) ]


{-| A phone held upright: the game pauses behind this menu (a full-screen
layer, shown by CSS only for a portrait touch screen; see `.portrait-menu`).
All symbols, no text (aria-labels only): a turn-the-phone picture, the
new-map and mute buttons, the map scale (growing dots) and the theme coins.
Turning it back resumes the game exactly where it was.
-}
viewPortraitMenu : String -> Bool -> Int -> Html Msg
viewPortraitMenu themeName muted mapScale =
    div [ class "portrait-menu", attribute "role" "dialog", attribute "aria-label" "Käännä laite vaakatilaan" ]
        [ -- turn the phone: an upright phone, a curved arrow, the phone on its side
          Svg.svg [ SA.viewBox "0 0 120 80", SA.class "portrait-menu__rotate", attribute "aria-hidden" "true" ]
            [ Svg.rect [ SA.x "8", SA.y "14", SA.width "30", SA.height "52", SA.rx "6", SA.class "pm-line" ] []
            , Svg.circle [ SA.cx "23", SA.cy "59", SA.r "2.5", SA.class "pm-dot" ] []
            , Svg.path [ SA.d "M46 26 C 58 8, 78 8, 86 22", SA.class "pm-line" ] []
            , Svg.path [ SA.d "M78 22 L 87 24 L 89 14", SA.class "pm-line" ] []
            , Svg.rect [ SA.x "58", SA.y "40", SA.width "54", SA.height "30", SA.rx "6", SA.class "pm-line portrait-menu__landscape" ] []
            , Svg.circle [ SA.cx "105", SA.cy "55", SA.r "2.5", SA.class "pm-dot" ] []
            ]
        , div [ class "portrait-menu__actions" ]
            [ div [ class "portrait-menu__row" ]
                [ Html.button [ class "portrait-menu__icon-btn", onClick NewGame, attribute "aria-label" "Uusi kartta" ]
                    [ -- a rolled-up map with a circular "new" arrow
                      Svg.svg [ SA.viewBox "0 0 64 64", SA.class "portrait-menu__icon", attribute "aria-hidden" "true" ]
                        [ Svg.path [ SA.d "M10 18 L 26 12 L 40 18 L 54 12 L 54 44 L 40 50 L 26 44 L 10 50 Z", SA.class "pm-map" ] []
                        , Svg.path [ SA.d "M26 12 L 26 44 M40 18 L 40 50", SA.class "pm-line" ] []
                        , Svg.path [ SA.d "M44 58 A 10 10 0 1 1 56 48", SA.class "pm-line pm-arrow" ] []
                        , Svg.path [ SA.d "M50 46 L 56 48 L 58 42", SA.class "pm-line pm-arrow" ] []
                        ]
                    ]
                , muteToggle "portrait-menu__icon-btn" muted
                ]
            , viewScaleChooser mapScale
            , div [ class "portrait-menu__themes" ]
                (List.map
                    (\( t, label ) ->
                        Html.button
                            [ class
                                (if t.name == themeName then
                                    "portrait-menu__coin portrait-menu__coin--active"

                                 else
                                    "portrait-menu__coin"
                                )
                            , onClick (ChooseTheme t.name)
                            , attribute "aria-label" label
                            , attribute "aria-pressed"
                                (if t.name == themeName then
                                    "true"

                                 else
                                    "false"
                                )
                            ]
                            [ img [ src ("art/" ++ t.menuCoin), alt "" ] [] ]
                    )
                    themeChoices
                )
            ]
        ]


{-| The map scales in half-steps (2 = 1x ... 6 = 3x), with their Finnish
labels.
-}
scaleChoices : List ( Int, String )
scaleChoices =
    [ ( 2, "Koko 1x" ), ( 3, "Koko 1,5x" ), ( 4, "Koko 2x" ), ( 5, "Koko 2,5x" ), ( 6, "Koko 3x" ) ]


{-| A map scale from the flags or a message: half-steps 2..6; anything else
is scale 1 (2).
-}
validScale : Int -> Int
validScale half =
    if half >= 2 && half <= 6 then
        half

    else
        2


{-| The scale a key pressed in the scale radio group picks, from the checked
one: the arrows step (wrapping round), Home and End jump to the ends. Other
keys pick nothing.
-}
nextScale : Int -> String -> Maybe Int
nextScale current key =
    let
        wrap n =
            if n > 6 then
                2

            else if n < 2 then
                6

            else
                n
    in
    case key of
        "ArrowRight" ->
            Just (wrap (validScale current + 1))

        "ArrowDown" ->
            Just (wrap (validScale current + 1))

        "ArrowLeft" ->
            Just (wrap (validScale current - 1))

        "ArrowUp" ->
            Just (wrap (validScale current - 1))

        "Home" ->
            Just 2

        "End" ->
            Just 6

        _ ->
            Nothing


scaleOptionId : Int -> String
scaleOptionId half =
    "scale-opt-" ++ String.fromInt half


{-| Move the keyboard focus to a scale option (a no-op if it is not shown).
-}
focusScale : Int -> Cmd Msg
focusScale half =
    Browser.Dom.focus (scaleOptionId half) |> Task.attempt (always NoOp)


{-| The map scale as a radio group: five round buttons, each with a dot that
grows with the scale (no text; aria-labels only). Only the checked one is in
the tab order; the arrows, Home and End pick and focus another.
-}
viewScaleChooser : Int -> Html Msg
viewScaleChooser mapScale =
    div
        [ class "portrait-menu__scales"
        , attribute "role" "radiogroup"
        , attribute "aria-label" "Kartan koko"
        , preventDefaultOn "keydown"
            (D.field "key" D.string
                |> D.andThen
                    (\k ->
                        case nextScale mapScale k of
                            Just half ->
                                D.succeed ( ChooseScale half, True )

                            Nothing ->
                                D.fail "other key"
                    )
            )
        ]
        (List.map
            (\( half, label ) ->
                let
                    checked =
                        half == mapScale
                in
                Html.button
                    [ class
                        (if checked then
                            "portrait-menu__scale portrait-menu__scale--active"

                         else
                            "portrait-menu__scale"
                        )
                    , Html.Attributes.id (scaleOptionId half)
                    , attribute "role" "radio"
                    , attribute "aria-checked"
                        (if checked then
                            "true"

                         else
                            "false"
                        )
                    , attribute "aria-label" label
                    , tabindex
                        (if checked then
                            0

                         else
                            -1
                        )
                    , onClick (ChooseScale half)
                    ]
                    [ Html.span
                        [ class "portrait-menu__scale-dot"
                        , style "width" (String.fromInt (8 * half) ++ "%")
                        , style "height" (String.fromInt (8 * half) ++ "%")
                        , attribute "aria-hidden" "true"
                        ]
                        []
                    ]
            )
            scaleChoices
        )


{-| The mute toggle in the top-left corner (portrait only, see `.mute`).
-}
viewMute : Bool -> Html Msg
viewMute muted =
    muteToggle "mute" muted


{-| A mute toggle with the given class: a speaker icon, crossed out when muted.
-}
muteToggle : String -> Bool -> Html Msg
muteToggle cls muted =
    Html.button
        [ class cls
        , onClick ToggleMute
        , attribute "aria-label"
            (if muted then
                "Äänet päälle"

             else
                "Äänet pois"
            )
        , attribute "aria-pressed"
            (if muted then
                "true"

             else
                "false"
            )
        ]
        [ Svg.svg [ SA.viewBox "0 0 24 24", SA.class "mute__icon", attribute "aria-hidden" "true" ]
            (Svg.path [ SA.d "M3 9h4l5-4v14l-5-4H3z", SA.class "mute__speaker" ] []
                :: (if muted then
                        [ Svg.path [ SA.d "M16 9l5 6M21 9l-5 6", SA.class "mute__wave" ] [] ]

                    else
                        [ Svg.path [ SA.d "M16 8.5a5 5 0 0 1 0 7M18.5 6a8.5 8.5 0 0 1 0 12", SA.class "mute__wave" ] [] ]
                   )
            )
        ]


pointer : String -> (Float -> Float -> Msg) -> Html.Attribute Msg
pointer event toMsg =
    custom event
        (D.map2 (\x y -> { message = toMsg x y, preventDefault = True, stopPropagation = True })
            (D.field "clientX" D.float)
            (D.field "clientY" D.float)
        )


viewDie : Model -> Html Msg
viewDie model =
    let
        move =
            if inputLocked model then
                Nothing

            else
                dieMoveWith model.game model.options.moves

        ( cx, cy ) =
            dieCentre model

        isFreeSail =
            case model.game.phase of
                Walking w ->
                    w.roll == Nothing

                _ ->
                    False

        modeClass =
            case move of
                Just RollToEscape ->
                    " die-drag--escape"

                Just SailFree ->
                    " die-drag--free-sail"

                _ ->
                    if isFreeSail then
                        " die-drag--free-sail"

                    else
                        ""

        state =
            (if model.drag /= Nothing then
                " die-drag--dragging"

             else if model.rolling then
                ""

             else if isWalking model.game then
                " die-drag--walk"

             else if move == Nothing then
                " die-drag--idle"

             else
                " die-drag--ready"
            )
                ++ modeClass

        hint =
            case move of
                Just RollToEscape ->
                    viewEscapeHint

                Just SailFree ->
                    viewFreeSailHint

                _ ->
                    if isFreeSail then
                        viewFreeSailHint

                    else
                        Html.text ""

        -- The die stays focusable while it rolls or the party walks, so the
        -- keyboard keeps its place between throws; it is only marked disabled.
        keys =
            [ preventDefaultOn "keydown"
                (D.field "key" D.string
                    |> D.andThen
                        (\k ->
                            case dieKey move k of
                                Just handled ->
                                    D.succeed handled

                                Nothing ->
                                    D.fail "other key"
                        )
                )
            , tabindex 0
            , attribute "role" "button"
            , attribute "aria-label" "Raahaa noppa kartalle ja heitä"
            ]
                ++ (if move == Nothing then
                        [ attribute "aria-disabled" "true" ]

                    else
                        []
                   )
    in
    div
        ([ class ("die-drag" ++ state)

         -- one style attribute: Elm's `style` cannot set the custom properties.
         -- The die sits at left/top 0 (style.css) and is moved by a transform,
         -- so moving it runs on its own compositing
         -- layer instead of laying out and repainting the board underneath.
         , attribute "style"
            (String.join "; "
                [ "transform: translate3d("
                    ++ String.fromFloat (cx - dieHalfOf model)
                    ++ "px, "
                    ++ String.fromFloat (cy - dieHalfOf model)
                    ++ "px, 0)"
                , "--die-size: " ++ String.fromFloat (2 * dieHalfOf model) ++ "px"
                , "--die-half: " ++ String.fromFloat (dieHalfOf model) ++ "px"
                ]
            )
         , pointer "pointerdown" DragStart
         , pointer "pointermove" DragMove
         , pointer "pointerup" DragEnd
         , on "pointercancel" (D.succeed DragCancel)
         ]
            ++ keys
        )
        [ hint
        , Html.Lazy.lazy3 viewDice (Maybe.withDefault 1 model.game.lastRoll) model.rolling model.throws
        ]


{-| Mini 1-pip and 2-pip die badges above the die when trapped (must roll 1–2).
-}
viewEscapeHint : Html Msg
viewEscapeHint =
    let
        miniDie pips =
            Svg.svg [ SA.viewBox "0 0 24 24", SA.class "die-hint__die", attribute "aria-hidden" "true" ]
                (Svg.rect [ SA.x "2", SA.y "2", SA.width "20", SA.height "20", SA.rx "4", SA.class "die-hint__box" ] []
                    :: List.map (\( cx, cy ) -> Svg.circle [ SA.cx cx, SA.cy cy, SA.r "2.3", SA.class "die-hint__pip" ] []) pips
                )
    in
    div [ class "die-hint die-hint--escape", attribute "aria-hidden" "true" ]
        [ miniDie [ ( "12", "12" ) ]
        , miniDie [ ( "7.5", "7.5" ), ( "16.5", "16.5" ) ]
        ]


{-| Mini wave + 2-dot badge above the die when out of sea fare (`SailFree`).
-}
viewFreeSailHint : Html Msg
viewFreeSailHint =
    div [ class "die-hint die-hint--sail", attribute "aria-hidden" "true" ]
        [ Svg.svg [ SA.viewBox "0 0 40 20", SA.class "die-hint__sail", attribute "aria-hidden" "true" ]
            [ Svg.path [ SA.d "M4 14 Q 10 9, 16 14 T 28 14 T 36 14", SA.class "die-hint__wave" ] []
            , Svg.circle [ SA.cx "14", SA.cy "6", SA.r "2.5", SA.class "die-hint__dot" ] []
            , Svg.circle [ SA.cx "26", SA.cy "6", SA.r "2.5", SA.class "die-hint__dot" ] []
            ]
        ]


{-| A key pressed on the focused die, given its legal move (`Nothing` while it
is busy or has no move). Enter and Space throw, or do nothing when there is
no move; both keep the browser from acting on them (Space would scroll).
Any other key (Tab, say) is left to the browser.
-}
dieKey : Maybe Move -> String -> Maybe ( Msg, Bool )
dieKey move key =
    if key == "Enter" || key == " " then
        case move of
            Just m ->
                Just ( Play m, True )

            Nothing ->
                Just ( NoOp, True )

    else
        Nothing


{-| The cube (lazy in `viewDie`, so a drag only moves its box).
-}
viewDice : Int -> Bool -> Int -> Html Msg
viewDice value rolling throws =
    Dice.view { value = value, rolling = rolling, throws = throws }


{-| The open event postcard: the theme's landscape picture (`Postcard.aspect`),
centred and sized to fit the screen with a margin, over a dimmed map. It stays
hidden until the picture has loaded (the one picked when the card was queued,
`Postcard.add`); one that fails to load (offline and never shown before, say)
falls back to the primary picture once, then is skipped (`Postcard.failed`).
No visible text (the event is the dialog's aria-label). A tap anywhere, Enter
or Space on the focused card, or Escape closes it.
-}
viewPostcard : Postcard.Deck -> Html Msg
viewPostcard deck =
    case deck.showing of
        Just { event, image } ->
            let
                ( aw, ah ) =
                    Postcard.aspect
            in
            div
                ([ class
                    (if deck.ready then
                        "postcard"

                     else
                        "postcard postcard--loading"
                    )
                 , attribute "style" ("--postcard-aspect: " ++ String.fromInt aw ++ " / " ++ String.fromInt ah)
                 , onClick DismissPostcard
                 , preventDefaultOn "keydown"
                    (D.field "key" D.string
                        |> D.andThen
                            (\k ->
                                if k == "Escape" then
                                    D.succeed ( DismissPostcard, True )

                                else
                                    D.fail "other key"
                            )
                    )
                 ]
                    ++ (if deck.ready then
                            [ attribute "role" "dialog"
                            , attribute "aria-modal" "true"
                            , attribute "aria-label" (Postcard.label event)
                            ]

                        else
                            [ attribute "aria-hidden" "true" ]
                       )
                )
                [ -- the whole card is the close control (a click bubbles to the layer)
                  Html.button
                    [ class "postcard__card"
                    , Html.Attributes.id postcardCloseId
                    , attribute "aria-label" "Sulje postikortti"
                    ]
                    [ img
                        [ class "postcard__img"
                        , src image
                        , alt ""
                        , on "load" (D.succeed PostcardLoaded)
                        , on "error" (D.succeed PostcardFailed)
                        ]
                        []
                    ]
                ]

        Nothing ->
            text ""


{-| A stamp as the board draws it: the event's picture in the active theme.
-}
stampView : Model -> Postcard.Event -> View.Map.Stamp
stampView model event =
    { id = Postcard.slug event
    , picture = Theme.albumPicture model.shippedPostcards model.theme event
    , label = "Postimerkki: " ++ Postcard.name event
    }


{-| The album viewer: the card of the opened stamp, larger than an earned
card (same shape), in the active theme (`Theme.albumPicture`). A tap on the
card or beside it, Escape, or Enter or Space on the focused card closes it;
the chevron buttons and the left and right arrows step through the album
(wrapping round). No visible text (aria-labels only).
-}
viewAlbum : List String -> Theme -> List Postcard.Event -> Maybe Postcard.Event -> Html Msg
viewAlbum shipped theme album viewing =
    case viewing of
        Just event ->
            let
                ( aw, ah ) =
                    Postcard.aspect

                nav cls label by path =
                    Html.button
                        [ class ("album__nav " ++ cls)
                        , attribute "aria-label" label
                        , custom "click" (D.succeed { message = StepAlbum by, stopPropagation = True, preventDefault = True })
                        ]
                        [ Svg.svg [ SA.viewBox "0 0 24 24", SA.class "album__chevron", attribute "aria-hidden" "true" ]
                            [ Svg.path [ SA.d path ] [] ]
                        ]
            in
            div
                [ class "postcard postcard--album"
                , attribute "style" ("--postcard-aspect: " ++ String.fromInt aw ++ " / " ++ String.fromInt ah)
                , attribute "role" "dialog"
                , attribute "aria-modal" "true"
                , attribute "aria-label" ("Postimerkkialbumi. " ++ Postcard.label event)
                , onClick CloseAlbum
                , preventDefaultOn "keydown"
                    (D.field "key" D.string
                        |> D.andThen
                            (\k ->
                                case k of
                                    "Escape" ->
                                        D.succeed ( CloseAlbum, True )

                                    "ArrowLeft" ->
                                        D.succeed ( StepAlbum -1, True )

                                    "ArrowRight" ->
                                        D.succeed ( StepAlbum 1, True )

                                    _ ->
                                        D.fail "other key"
                            )
                    )
                ]
                ([ Html.button
                    [ class "postcard__card"
                    , Html.Attributes.id albumCloseId
                    , attribute "aria-label" "Sulje postikortti"
                    ]
                    [ case Theme.albumPicture shipped theme event of
                        Just picture ->
                            img [ class "postcard__img", src picture, alt "" ] []

                        Nothing ->
                            text ""
                    ]
                 ]
                    ++ (if List.length album > 1 then
                            [ nav "album__nav--prev" "Edellinen postikortti" -1 "M15 4 L7 12 L15 20"
                            , nav "album__nav--next" "Seuraava postikortti" 1 "M9 4 L17 12 L9 20"
                            ]

                        else
                            []
                       )
                )

        Nothing ->
            text ""


{-| Game over: the map dims and the treasure (won) or the pirates (lost)
coin rises in the middle; tap anywhere for a new map. No visible text.
-}
viewBanner : Theme -> Game.Model -> Html Msg
viewBanner theme g =
    if Game.isGameOver g then
        let
            ( file, label ) =
                if Game.isWon g then
                    ( "art/" ++ theme.artDir ++ "coin-treasure.svg", "Voitit! Aarressaaren aarre on turvassa. Napauta uudelleen." )

                else
                    ( "art/" ++ theme.artDir ++ "coin-pirates.svg", "Hävisit! Miehistö nousi kapinaan. Napauta uudelleen." )
        in
        div
            [ class
                (if Game.isWon g then
                    "endscreen endscreen--won"

                 else
                    "endscreen endscreen--lost"
                )
            , onClick Reload
            , attribute "role" "button"
            , attribute "aria-label" label
            , tabindex 0
            ]
            [ img [ class "endscreen__coin", src file, alt "" ] [] ]

    else
        text ""
