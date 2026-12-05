module Map exposing
    ( Edge
    , Kind(..)
    , Landmass
    , Map
    , Node
    , SpecialPlace(..)
    , Style(..)
    , Transport(..)
    , generate
    , generateWith
    , getNode
    , height
    , homeId
    , isConnected
    , isStop
    , neighbours
    , nodeList
    , nodeName
    , reachableFrom
    , startIds
    , stoneSlots
    , stopCount
    , width
    )

{-| Procedurally generated Caribbean treasure map.

The board is a set of islands (landmasses). Ports on the same island are
joined by land routes (dotted paths); islands are joined by sea routes
(paid, but sea legs have fewer dots per distance, so ships are faster), and a
handful of long-distance air routes ("ilmapallo", a hot-air balloon) join ports
directly.


## Theme mapping (Afrikan tähti -> Aarrekartta, Caribbean)

  - Tangier (start) -> **Tortuga**, the pirate haven where the game starts.
    `Start` node, id 0.
  - Cairo (second start / return point) -> **Merirosvojen poukama**
    (the pirates' cove). `Start` node, id 1. The treasure (Aarressaaren aarre, the Star of the original) may be returned to
    either Tortuga or the cove.
  - Cape Town (first arrival +500) -> **Port Royal** (`Special Bounty`):
    the governor pays a privateer's bounty on the first visit.
  - Gold Coast (gems pay double) -> **Cartagena** (`Special TreasurePort`):
    the Spanish treasure port, gems found there are worth double.
  - Slave Coast (blank = skip 3 turns) -> **Hurrikaaniranta**
    (`Special HurricaneCoast`): an empty stone there means a hurricane, sit
    out 3 turns. Renamed to avoid the slavery theme.
  - St. Helena (leave only on 1-2) -> **Autiosaari** (`Island`): a lone
    islet reachable only by sea/air; arriving there maroons you.
  - Sahara (Bedouins, freed on 1-2) -> **Mangrovesuo** (`Special Swamp`):
    swamp dots on some land routes; stepping on one ends the move and you are
    stuck until you roll 1 or 2.
  - Red dots -> ports named after real Caribbean towns, grouped by island
    (Kuuba, Jamaika, Hispaniola, Puerto Rico, Bahama, ...). Island and port
    names are flavour only; geography is random.


## Generation

  - 23 stops (30% fewer than the first version's 33): 2 starts, Port Royal,
    17 plain red dots, Cartagena,
    Hurrikaaniranta and Autiosaari. Every node except the two starts holds a
    face-down coin (`stoneSlots`).
  - Stops are placed on a jittered 8x5 grid (guaranteed spacing), clustered
    into islands (nearest of 4 random island seeds), and pulled a little
    towards their island centroid to open up sea between islands. An island's
    long side is squeezed so its drawn box is at most 2:1 (`islandAspectCap`).
  - Land routes: a minimum spanning tree inside each island, plus a few extra
    non-crossing land routes. Sea routes: a minimum spanning tree over the
    islands (closest port pairs), plus a few extras. This makes the map
    connected by construction. Air routes: up to 5 long direct links.
  - Each land/sea route gets 0-3 intermediate dots (waypoints) depending on
    length (short legs join two places directly; a swamp route keeps its
    dot). Node count is typically 44-50 (it was 74-79 before the route-dot and town
    cuts), so about 42-47 coins.

Coordinates are in a 0..1000 x 0..700 space.

-}

import Array exposing (Array)
import Dict exposing (Dict)
import Random
import Set exposing (Set)



-- TYPES


{-| How a route is travelled.
-}
type Transport
    = Land
    | Sea
    | Air


{-| Special places adapted from Afrikan tähti, see the module docs.
-}
type SpecialPlace
    = Bounty
    | TreasurePort
    | HurricaneCoast
    | Swamp


{-| What a node is.

  - `Start`: Tortuga / pirates' cove; Aarressaaren aarre must be brought back here.
  - `RedDot`: a port with a hidden stone.
  - `LandPath`: a dot on a land route.
  - `SeaPath`: a dot on a sea route.
  - `Island`: the marooning islet (red dot with a stone).
  - `Special`: see `SpecialPlace`. Bounty/TreasurePort/HurricaneCoast are
    ports; Swamp is a dot on a land route.

-}
type Kind
    = Start
    | RedDot
    | LandPath
    | SeaPath
    | Island
    | Special SpecialPlace


{-| A place on the map. `landmass` is the island the node lies on (`Nothing`
for dots out at sea).
-}
type alias Node =
    { id : Int
    , name : String
    , kind : Kind
    , x : Float
    , y : Float
    , landmass : Maybe Int
    }


{-| An undirected route segment between two neighbouring nodes.
-}
type alias Edge =
    { from : Int
    , to : Int
    , transport : Transport
    }


{-| An island, for drawing coastlines around its nodes.
-}
type alias Landmass =
    { id : Int
    , name : String
    , nodeIds : List Int
    }


{-| How the board looks; the routes and rules are the same in both.

  - `IslandsInSea`: islands (the landmasses) in open sea.
  - `LandWithLakes`: one mainland; the sea routes cross lakes (`lakes`).

-}
type Style
    = IslandsInSea
    | LandWithLakes


{-| The whole map. `lakes` (only for `LandWithLakes`) are water outlines: one
convex polygon per connected run of sea route, reaching close to the ports
it joins.
-}
type alias Map =
    { nodes : Dict Int Node
    , edges : List Edge
    , landmasses : List Landmass
    , style : Style
    , lakes : List (List ( Float, Float ))
    }



-- CONSTANTS


{-| Width of the coordinate space.
-}
width : Float
width =
    1000


{-| Height of the coordinate space.
-}
height : Float
height =
    700


{-| Number of stop nodes (ports, starts, specials).
-}
stopCount : Int
stopCount =
    23


gridCols : Int
gridCols =
    8


gridRows : Int
gridRows =
    5


islandCount : Int
islandCount =
    4


{-| How far stops stay from their island centroid (1 = not pulled in). With
fewer islands (4, was 7) the islands are spread wider (was 0.72) so they fill
the sea the removed islands left.
-}
islandSpread : Float
islandSpread =
    0.95


{-| Longest-to-shortest side cap of an island's drawn bounding box (its
stops plus `islandPadding`), so no island becomes a stretched sliver. Route
dots wiggle a little, so the drawn islands stay within about 2.2:1.
-}
islandAspectCap : Float
islandAspectCap =
    2


{-| Drawing units the sand shoreline adds around an island's stops (both sides
together).
-}
islandPadding : Float
islandPadding =
    78


extraLandRoutes : Int
extraLandRoutes =
    3


extraSeaRoutes : Int
extraSeaRoutes =
    4


airRouteCount : Int
airRouteCount =
    5


swampCount : Int
swampCount =
    2



-- QUERIES


{-| Look up a node.
-}
getNode : Int -> Map -> Maybe Node
getNode id map =
    Dict.get id map.nodes


{-| Name of a node, or an empty string.
-}
nodeName : Int -> Map -> String
nodeName id map =
    getNode id map |> Maybe.map .name |> Maybe.withDefault ""


{-| All nodes ordered by id.
-}
nodeList : Map -> List Node
nodeList map =
    Dict.values map.nodes


{-| Neighbours of a node along routes of the given transport.
-}
neighbours : Transport -> Int -> Map -> List Int
neighbours transport id map =
    List.filterMap
        (\e ->
            if e.transport /= transport then
                Nothing

            else if e.from == id then
                Just e.to

            else if e.to == id then
                Just e.from

            else
                Nothing
        )
        map.edges


{-| Does movement end when entering a node of this kind? (red dots and every
named place; also the swamp.)
-}
isStop : Kind -> Bool
isStop kind =
    case kind of
        LandPath ->
            False

        SeaPath ->
            False

        _ ->
            True


{-| Ids of the nodes that hold a coin at setup, ascending: every node except
the two starts (path dots included).
-}
stoneSlots : Map -> List Int
stoneSlots map =
    nodeList map |> List.filter (\n -> n.kind /= Start) |> List.map .id


{-| Ids of the start nodes (Tortuga first).
-}
startIds : Map -> List Int
startIds map =
    nodeList map |> List.filter (\n -> n.kind == Start) |> List.map .id


{-| The node where the explorer starts (Tortuga).
-}
homeId : Int
homeId =
    0


{-| All nodes reachable from a node using any transport.
-}
reachableFrom : Int -> Map -> Set Int
reachableFrom start map =
    let
        adjacency =
            List.foldl
                (\e acc ->
                    acc
                        |> Dict.update e.from (\m -> Just (e.to :: Maybe.withDefault [] m))
                        |> Dict.update e.to (\m -> Just (e.from :: Maybe.withDefault [] m))
                )
                Dict.empty
                map.edges

        go frontier seen =
            case frontier of
                [] ->
                    seen

                n :: rest ->
                    let
                        next =
                            Dict.get n adjacency
                                |> Maybe.withDefault []
                                |> List.filter (\m -> not (Set.member m seen))
                    in
                    go (next ++ rest) (List.foldl Set.insert seen next)
    in
    go [ start ] (Set.singleton start)


{-| Is every node reachable from every other node?
-}
isConnected : Map -> Bool
isConnected map =
    case Dict.keys map.nodes of
        [] ->
            True

        first :: _ ->
            Set.size (reachableFrom first map) == Dict.size map.nodes



-- GENERATION


type alias Point =
    { x : Float, y : Float }


type alias Route =
    { a : Int
    , b : Int
    , transport : Transport
    }


{-| Generate a map deterministically from a seed, in the island style.
-}
generate : Int -> Map
generate =
    generateWith IslandsInSea


{-| Generate the map for a seed in a given style. The graph (nodes, routes,
places) depends only on the seed; the style adds the lakes for drawing.
-}
generateWith : Style -> Int -> Map
generateWith style seedValue =
    let
        base =
            generateGraph seedValue
    in
    case style of
        IslandsInSea ->
            base

        LandWithLakes ->
            { base | style = LandWithLakes, lakes = lakesOf base }


{-| Lakes for the land-with-lakes style: every connected run of sea dots,
plus points 65% of the way towards each port it touches (so ports sit on the
shore), and a short stretch around direct port-to-port sea routes.
-}
lakesOf : Map -> List (List ( Float, Float ))
lakesOf map =
    let
        seaEdges =
            List.filter (\e -> e.transport == Sea) map.edges

        isDot id =
            Maybe.map .kind (getNode id map) == Just SeaPath

        pos id =
            getNode id map |> Maybe.map (\n -> ( n.x, n.y )) |> Maybe.withDefault ( 0, 0 )

        toward ( ax, ay ) ( bx, by ) t =
            ( ax + (bx - ax) * t, ay + (by - ay) * t )

        dots =
            nodeList map |> List.filter (\n -> n.kind == SeaPath) |> List.map .id

        -- connected runs of sea dots
        component start =
            let
                grow frontier seen =
                    case frontier of
                        [] ->
                            seen

                        id :: rest ->
                            let
                                next =
                                    neighbours Sea id map |> List.filter (\n -> isDot n && not (List.member n seen))
                            in
                            grow (rest ++ next) (seen ++ next)
            in
            grow [ start ] [ start ]

        components =
            List.foldl
                (\d acc ->
                    if List.any (List.member d) acc then
                        acc

                    else
                        acc ++ [ component d ]
                )
                []
                dots

        lakeOf comp =
            comp
                |> List.concatMap
                    (\d ->
                        pos d
                            :: (neighbours Sea d map
                                    |> List.filter (not << isDot)
                                    |> List.map (\portId -> toward (pos d) (pos portId) 0.65)
                               )
                    )

        directLakes =
            seaEdges
                |> List.filter (\e -> not (isDot e.from) && not (isDot e.to))
                |> List.map (\e -> [ toward (pos e.from) (pos e.to) 0.3, toward (pos e.from) (pos e.to) 0.7 ])
    in
    List.map lakeOf components ++ directLakes


{-| The map graph for a seed (island style, no lakes).
-}
generateGraph : Int -> Map
generateGraph seedValue =
    let
        seed0 =
            Random.initialSeed seedValue

        cells =
            List.range 0 (gridRows - 1)
                |> List.concatMap (\r -> List.map (\c -> ( c, r )) (List.range 0 (gridCols - 1)))

        ( shuffledCells, seed1 ) =
            shuffle cells seed0

        ( rawPoints, seed2 ) =
            jitterCells (List.take stopCount shuffledCells) seed1

        rawArray =
            Array.fromList rawPoints

        -- Island clustering: nearest of a few random seed points.
        ( clusterSeeds, seed3 ) =
            shuffle (List.range 0 (stopCount - 1)) seed2
                |> Tuple.mapFirst (List.take islandCount)

        nearestSeed p =
            clusterSeeds
                |> List.indexedMap (\ci si -> ( distance p (pointAt rawArray si), ci ))
                |> List.minimum
                |> Maybe.map Tuple.second
                |> Maybe.withDefault 0

        clusterOf0 =
            Array.map nearestSeed rawArray

        -- Roles in raw point index space.
        indexed =
            List.indexedMap Tuple.pair rawPoints

        argMax f candidates =
            candidates
                |> List.map (\( i, p ) -> ( f p, i ))
                |> List.maximum
                |> Maybe.map Tuple.second
                |> Maybe.withDefault 0

        tortuga =
            argMax (\p -> -(p.x + p.y)) indexed

        cove =
            argMax (\p -> p.x + p.y) (List.filter (\( i, _ ) -> i /= tortuga) indexed)

        portRoyal =
            argMax (\p -> p.y - abs (p.x - width / 2))
                (List.filter (\( i, _ ) -> i /= tortuga && i /= cove) indexed)

        others =
            List.filter (\i -> i /= tortuga && i /= cove && i /= portRoyal) (List.range 0 (stopCount - 1))

        ( shuffledOthers, seed4 ) =
            shuffle others seed3

        -- The marooning islet gets its own cluster: prefer a point near the map edge.
        islet =
            shuffledOthers
                |> List.take 6
                |> List.map (\i -> ( edgeDistance (pointAt rawArray i), i ))
                |> List.minimum
                |> Maybe.map Tuple.second
                |> Maybe.withDefault 3

        restOthers =
            List.filter ((/=) islet) shuffledOthers

        treasurePort =
            List.head restOthers |> Maybe.withDefault 4

        hurricane =
            List.head (List.drop 1 restOthers) |> Maybe.withDefault 5

        reds =
            List.drop 2 restOthers

        isletCluster =
            islandCount

        clusterOf =
            Array.set islet isletCluster clusterOf0

        clusterIds =
            Array.toList clusterOf |> Set.fromList |> Set.toList

        membersOf c =
            List.filter (\i -> Array.get i clusterOf == Just c) (List.range 0 (stopCount - 1))

        -- Pull points towards their island centroid to open up the sea.
        centroid c =
            let
                ms =
                    List.map (pointAt rawArray) (membersOf c)

                n =
                    toFloat (max 1 (List.length ms))
            in
            { x = List.sum (List.map .x ms) / n, y = List.sum (List.map .y ms) / n }

        centroids =
            Dict.fromList (List.map (\c -> ( c, centroid c )) clusterIds)

        -- Squeeze an island's long side so its drawn shape (stops plus the
        -- sand padding) is at most `islandAspectCap`:1, never a long sliver.
        squeeze c =
            let
                ms =
                    List.map (pointAt rawArray) (membersOf c)

                spanOf f =
                    islandSpread * ((List.maximum (List.map f ms) |> Maybe.withDefault 0) - (List.minimum (List.map f ms) |> Maybe.withDefault 0))

                ( w, h ) =
                    ( spanOf .x, spanOf .y )

                fit long short =
                    if long + islandPadding > islandAspectCap * (short + islandPadding) && long > 0 then
                        max 0 (islandAspectCap * (short + islandPadding) - islandPadding) / long

                    else
                        1
            in
            ( fit w h, fit h w )

        squeezes =
            Dict.fromList (List.map (\c -> ( c, squeeze c )) clusterIds)

        points =
            Array.indexedMap
                (\i p ->
                    case Array.get i clusterOf |> Maybe.andThen (\c -> Maybe.map2 Tuple.pair (Dict.get c centroids) (Dict.get c squeezes)) of
                        Just ( ctr, ( fx, fy ) ) ->
                            { x = ctr.x + islandSpread * fx * (p.x - ctr.x), y = ctr.y + islandSpread * fy * (p.y - ctr.y) }

                        Nothing ->
                            p
                )
                rawArray

        dist i j =
            distance (pointAt points i) (pointAt points j)

        -- Land: MST inside each island.
        landTree =
            List.concatMap (\c -> minimumSpanningTree dist (membersOf c)) clusterIds

        -- Sea: MST over islands using closest port pairs.
        closestPair c1 c2 =
            List.concatMap (\i -> List.map (\j -> ( dist i j, i, j )) (membersOf c2)) (membersOf c1)
                |> List.minimum
                |> Maybe.map (\( _, i, j ) -> ( i, j ))

        islandPairs =
            List.concatMap
                (\c1 ->
                    List.filterMap
                        (\c2 ->
                            if c1 < c2 then
                                Just ( c1, c2 )

                            else
                                Nothing
                        )
                        clusterIds
                )
                clusterIds

        islandLinks =
            List.filterMap (\( c1, c2 ) -> closestPair c1 c2 |> Maybe.map (\p -> ( ( c1, c2 ), p ))) islandPairs

        clusterDist ( _, ( i, j ) ) =
            dist i j

        seaTree =
            minimumSpanningTreeBy clusterIds islandLinks clusterDist

        baseRoutes =
            List.map (\( i, j ) -> { a = i, b = j, transport = Land }) landTree
                ++ List.map (\( i, j ) -> { a = i, b = j, transport = Sea }) seaTree

        -- Extra land routes inside islands.
        sameCluster i j =
            Array.get i clusterOf == Array.get j clusterOf

        connected routes i j =
            List.any (\r -> (r.a == i && r.b == j) || (r.a == j && r.b == i)) routes

        landCandidates =
            allPairs
                |> List.filter (\( i, j ) -> sameCluster i j && dist i j < 230)

        ( shuffledLand, seed5 ) =
            shuffle landCandidates seed4

        withLand =
            addNonCrossing points Land extraLandRoutes shuffledLand baseRoutes

        seaCandidates =
            islandLinks
                |> List.map Tuple.second
                |> List.filter (\( i, j ) -> dist i j < 320)

        ( shuffledSea, seed6 ) =
            shuffle seaCandidates seed5

        withSea =
            addNonCrossing points Sea extraSeaRoutes shuffledSea withLand

        -- Air routes: long direct links between ports.
        airCandidates =
            allPairs
                |> List.filter (\( i, j ) -> dist i j > 300 && dist i j < 650 && not (connected withSea i j))

        ( shuffledAir, seed7 ) =
            shuffle airCandidates seed6

        airRoutes =
            List.foldl
                (\( i, j ) ( acc, used ) ->
                    if List.length acc >= airRouteCount || Set.member i used || Set.member j used then
                        ( acc, used )

                    else
                        ( { a = i, b = j, transport = Air } :: acc, Set.insert i (Set.insert j used) )
                )
                ( [], Set.empty )
                shuffledAir
                |> Tuple.first
                |> List.reverse

        surfaceRoutes =
            withSea

        -- Swamps: on land routes not touching a start.
        swampCandidates =
            surfaceRoutes
                |> List.indexedMap Tuple.pair
                |> List.filter
                    (\( _, r ) ->
                        r.transport == Land && not (List.member r.a [ tortuga, cove ]) && not (List.member r.b [ tortuga, cove ])
                    )
                |> List.map Tuple.first

        ( shuffledSwamps, seed8 ) =
            shuffle swampCandidates seed7

        swampRoutes =
            Set.fromList (List.take swampCount shuffledSwamps)

        -- Renumber stops: 0 Tortuga, 1 cove, 2 Port Royal, 3 islet, 4 Cartagena, 5 hurricane coast, then ports.
        order =
            [ tortuga, cove, portRoyal, islet, treasurePort, hurricane ] ++ reds

        newId =
            Dict.fromList (List.indexedMap (\n i -> ( i, n )) order)

        idOf i =
            Dict.get i newId |> Maybe.withDefault i

        -- Island names and port names.
        ( shuffledCatalog, seed9 ) =
            shuffle islandCatalog seed8

        realClusters =
            List.filter ((/=) isletCluster) clusterIds

        clusterInfo =
            List.map2 Tuple.pair realClusters (shuffledCatalog ++ List.repeat islandCount ( "Nimetön saari", [] ))
                |> Dict.fromList

        ( shuffledFallback, seed10 ) =
            shuffle fallbackNames seed9

        portNames =
            assignPortNames reds clusterOf clusterInfo shuffledFallback

        stopKind i =
            if i == tortuga || i == cove then
                Start

            else if i == portRoyal then
                Special Bounty

            else if i == islet then
                Island

            else if i == treasurePort then
                Special TreasurePort

            else if i == hurricane then
                Special HurricaneCoast

            else
                RedDot

        stopName i =
            if i == tortuga then
                "Tortuga"

            else if i == cove then
                "Merirosvojen poukama"

            else if i == portRoyal then
                "Port Royal"

            else if i == islet then
                "Autiosaari"

            else if i == treasurePort then
                "Cartagena"

            else if i == hurricane then
                "Hurrikaaniranta"

            else
                Dict.get i portNames |> Maybe.withDefault "Satama"

        landmassIndex =
            Dict.fromList (List.indexedMap (\n c -> ( c, n )) clusterIds)

        landmassOf i =
            Array.get i clusterOf |> Maybe.andThen (\c -> Dict.get c landmassIndex)

        stopNodes =
            List.map
                (\i ->
                    let
                        p =
                            pointAt points i
                    in
                    { id = idOf i, name = stopName i, kind = stopKind i, x = p.x, y = p.y, landmass = landmassOf i }
                )
                (List.range 0 (stopCount - 1))

        ( wiggles, _ ) =
            Random.step (Random.list (List.length surfaceRoutes) (Random.list 3 (Random.float -1 1))) seed10

        ( waypointNodes, surfaceEdges, _ ) =
            List.foldl
                (\( k, ( route, wiggle ) ) ( nodesAcc, edgesAcc, nextId ) ->
                    let
                        ( ns, es ) =
                            expandRoute
                                { route = route
                                , from = pointAt points route.a
                                , to = pointAt points route.b
                                , fromId = idOf route.a
                                , toId = idOf route.b
                                , firstId = nextId
                                , wiggle = wiggle
                                , swamp = Set.member k swampRoutes
                                , landmass = landmassOf route.a
                                }
                    in
                    ( nodesAcc ++ ns, edgesAcc ++ es, nextId + List.length ns )
                )
                ( [], [], stopCount )
                (List.indexedMap Tuple.pair (List.map2 Tuple.pair surfaceRoutes wiggles))

        airEdges =
            List.map (\r -> { from = idOf r.a, to = idOf r.b, transport = Air }) airRoutes

        allNodes =
            stopNodes ++ waypointNodes

        landmasses =
            List.map
                (\c ->
                    let
                        lm =
                            Dict.get c landmassIndex |> Maybe.withDefault 0
                    in
                    { id = lm
                    , name =
                        if c == isletCluster then
                            "Autiosaari"

                        else
                            Dict.get c clusterInfo |> Maybe.map Tuple.first |> Maybe.withDefault "Saari"
                    , nodeIds =
                        allNodes |> List.filter (\n -> n.landmass == Just lm) |> List.map .id
                    }
                )
                clusterIds
    in
    { nodes = Dict.fromList (List.map (\n -> ( n.id, n )) allNodes)
    , edges = surfaceEdges ++ airEdges
    , landmasses = landmasses
    , style = IslandsInSea
    , lakes = []
    }


allPairs : List ( Int, Int )
allPairs =
    List.range 0 (stopCount - 1)
        |> List.concatMap (\i -> List.map (\j -> ( i, j )) (List.range (i + 1) (stopCount - 1)))


assignPortNames : List Int -> Array Int -> Dict Int ( String, List String ) -> List String -> Dict Int String
assignPortNames reds clusterOf clusterInfo fallback =
    let
        step i ( names, used, spare ) =
            let
                candidates =
                    Array.get i clusterOf
                        |> Maybe.andThen (\c -> Dict.get c clusterInfo)
                        |> Maybe.map Tuple.second
                        |> Maybe.withDefault []
                        |> List.filter (\n -> not (Set.member n used))
            in
            case candidates of
                n :: _ ->
                    ( Dict.insert i n names, Set.insert n used, spare )

                [] ->
                    case spare of
                        s :: rest ->
                            ( Dict.insert i s names, Set.insert s used, rest )

                        [] ->
                            ( Dict.insert i ("Satama " ++ String.fromInt i) names, used, [] )

        ( result, _, _ ) =
            List.foldl step ( Dict.empty, Set.empty, fallback ) reds
    in
    result


type alias RouteSpec =
    { route : Route
    , from : Point
    , to : Point
    , fromId : Int
    , toId : Int
    , firstId : Int
    , wiggle : List Float
    , swamp : Bool
    , landmass : Maybe Int
    }


{-| Turn a route between two stops into a chain of waypoint nodes and edges.
Sea legs get fewer dots per distance than land legs (ships are faster).
-}
expandRoute : RouteSpec -> ( List Node, List Edge )
expandRoute spec =
    let
        d =
            distance spec.from spec.to

        -- About 30% fewer dots than the first version (which used 1-3 dots
        -- at d/150 sea, d/95 land): short legs may now join two places
        -- directly; a swamp route keeps its one swamp dot.
        minimum =
            if spec.swamp then
                1

            else
                0

        count =
            case spec.route.transport of
                Sea ->
                    clamp minimum 3 (round (d / 260))

                _ ->
                    clamp minimum 3 (round (d / 165))

        dx =
            spec.to.x - spec.from.x

        dy =
            spec.to.y - spec.from.y

        len =
            max 1 d

        amplitude =
            if spec.route.transport == Sea then
                22

            else
                10

        swampIndex =
            (count + 1) // 2

        waypoint m w =
            let
                t =
                    toFloat m / toFloat (count + 1)

                offset =
                    w * amplitude
            in
            { id = spec.firstId + m - 1
            , name =
                if spec.swamp && m == swampIndex then
                    "Mangrovesuo"

                else if spec.route.transport == Sea then
                    "Avomeri"

                else
                    "Polku"
            , kind =
                if spec.swamp && m == swampIndex then
                    Special Swamp

                else if spec.route.transport == Sea then
                    SeaPath

                else
                    LandPath
            , x = clamp 0 width (spec.from.x + t * dx - dy / len * offset)
            , y = clamp 0 height (spec.from.y + t * dy + dx / len * offset)
            , landmass =
                if spec.route.transport == Sea then
                    Nothing

                else
                    spec.landmass
            }

        nodes =
            List.map2 waypoint (List.range 1 count) (spec.wiggle ++ List.repeat count 0)

        chain =
            spec.fromId :: List.map .id nodes ++ [ spec.toId ]

        edges =
            List.map2 (\a b -> { from = a, to = b, transport = spec.route.transport }) chain (List.drop 1 chain)
    in
    ( nodes, edges )


{-| Add up to `limit` extra routes that do not cross existing surface routes
or pass too close to a third stop.
-}
addNonCrossing : Array Point -> Transport -> Int -> List ( Int, Int ) -> List Route -> List Route
addNonCrossing points transport limit candidates routes =
    List.foldl
        (\( i, j ) ( acc, added ) ->
            let
                pi =
                    pointAt points i

                pj =
                    pointAt points j

                exists =
                    List.any (\r -> (r.a == i && r.b == j) || (r.a == j && r.b == i)) acc

                crosses =
                    List.any
                        (\r ->
                            not (r.a == i || r.a == j || r.b == i || r.b == j)
                                && segmentsIntersect pi pj (pointAt points r.a) (pointAt points r.b)
                        )
                        acc

                tooClose =
                    List.range 0 (Array.length points - 1)
                        |> List.any (\k -> k /= i && k /= j && pointSegmentDistance (pointAt points k) pi pj < 35)
            in
            if added >= limit || exists || crosses || tooClose then
                ( acc, added )

            else
                ( acc ++ [ { a = i, b = j, transport = transport } ], added + 1 )
        )
        ( routes, 0 )
        candidates
        |> Tuple.first


{-| Prim's minimum spanning tree over the given vertices.
-}
minimumSpanningTree : (Int -> Int -> Float) -> List Int -> List ( Int, Int )
minimumSpanningTree dist vertices =
    let
        grow inTree outside acc =
            if List.isEmpty outside then
                List.reverse acc

            else
                let
                    best =
                        Set.toList inTree
                            |> List.concatMap (\i -> List.map (\j -> ( dist i j, i, j )) outside)
                            |> List.minimum
                in
                case best of
                    Just ( _, i, j ) ->
                        grow (Set.insert j inTree) (List.filter ((/=) j) outside) (( i, j ) :: acc)

                    Nothing ->
                        List.reverse acc
    in
    case vertices of
        [] ->
            []

        first :: rest ->
            grow (Set.singleton first) rest []


{-| Prim's MST over clusters, where candidate links carry their endpoints.
Returns the chosen links' stop pairs.
-}
minimumSpanningTreeBy : List Int -> List ( ( Int, Int ), ( Int, Int ) ) -> (( ( Int, Int ), ( Int, Int ) ) -> Float) -> List ( Int, Int )
minimumSpanningTreeBy clusters links weight =
    let
        grow inTree acc =
            if Set.size inTree >= List.length clusters then
                List.reverse acc

            else
                let
                    best =
                        links
                            |> List.filter
                                (\( ( c1, c2 ), _ ) -> Set.member c1 inTree /= Set.member c2 inTree)
                            |> List.map (\l -> ( weight l, l ))
                            |> List.sortBy Tuple.first
                            |> List.head
                in
                case best of
                    Just ( _, ( ( c1, c2 ), pair ) ) ->
                        grow (Set.insert c1 (Set.insert c2 inTree)) (pair :: acc)

                    Nothing ->
                        List.reverse acc
    in
    case clusters of
        [] ->
            []

        first :: _ ->
            grow (Set.singleton first) []



-- GEOMETRY AND RANDOM HELPERS


pointAt : Array Point -> Int -> Point
pointAt points i =
    Array.get i points |> Maybe.withDefault { x = 0, y = 0 }


distance : Point -> Point -> Float
distance a b =
    sqrt ((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2)


edgeDistance : Point -> Float
edgeDistance p =
    List.minimum [ p.x, width - p.x, p.y, height - p.y ] |> Maybe.withDefault 0


orientation : Point -> Point -> Point -> Float
orientation a b c =
    (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)


segmentsIntersect : Point -> Point -> Point -> Point -> Bool
segmentsIntersect p1 p2 p3 p4 =
    let
        d1 =
            orientation p3 p4 p1

        d2 =
            orientation p3 p4 p2

        d3 =
            orientation p1 p2 p3

        d4 =
            orientation p1 p2 p4
    in
    (d1 * d2 < 0) && (d3 * d4 < 0)


pointSegmentDistance : Point -> Point -> Point -> Float
pointSegmentDistance p a b =
    let
        dx =
            b.x - a.x

        dy =
            b.y - a.y

        lenSq =
            dx * dx + dy * dy

        t =
            if lenSq == 0 then
                0

            else
                clamp 0 1 (((p.x - a.x) * dx + (p.y - a.y) * dy) / lenSq)
    in
    distance p { x = a.x + t * dx, y = a.y + t * dy }


jitterCells : List ( Int, Int ) -> Random.Seed -> ( List Point, Random.Seed )
jitterCells cells seed =
    let
        ( offsets, seed1 ) =
            Random.step (Random.list (List.length cells) (Random.pair (Random.float -1 1) (Random.float -1 1))) seed

        cellW =
            width / toFloat gridCols

        cellH =
            height / toFloat gridRows

        toPoint ( c, r ) ( dx, dy ) =
            { x = (toFloat c + 0.5) * cellW + dx * cellW * 0.28
            , y = (toFloat r + 0.5) * cellH + dy * cellH * 0.28
            }
    in
    ( List.map2 toPoint cells offsets, seed1 )


shuffle : List a -> Random.Seed -> ( List a, Random.Seed )
shuffle list seed =
    let
        ( keys, seed1 ) =
            Random.step (Random.list (List.length list) (Random.float 0 1)) seed
    in
    ( List.map2 Tuple.pair keys list
        |> List.sortBy Tuple.first
        |> List.map Tuple.second
    , seed1
    )



-- NAMES


islandCatalog : List ( String, List String )
islandCatalog =
    [ ( "Kuuba", [ "Havanna", "Santiago de Cuba", "Matanzas", "Baracoa", "Cienfuegos", "Camagüey", "Holguín" ] )
    , ( "Jamaika", [ "Kingston", "Montego Bay", "Ocho Rios", "Port Antonio", "Negril", "Spanish Town" ] )
    , ( "Hispaniola", [ "Santo Domingo", "Port-au-Prince", "Cap-Haïtien", "Puerto Plata", "Jacmel", "La Romana" ] )
    , ( "Puerto Rico", [ "San Juan", "Ponce", "Mayagüez", "Arecibo", "Fajardo", "Aguadilla" ] )
    , ( "Bahama", [ "Nassau", "Freeport", "Andros", "Eleuthera", "Exuma", "Bimini" ] )
    , ( "Trinidad", [ "Port of Spain", "San Fernando", "Chaguaramas", "Arima", "Scarborough" ] )
    , ( "Barbados", [ "Bridgetown", "Speightstown", "Holetown", "Oistins" ] )
    , ( "Martinique", [ "Fort-de-France", "Saint-Pierre", "Le Marin", "La Trinité" ] )
    , ( "Guadeloupe", [ "Pointe-à-Pitre", "Basse-Terre", "Le Moule", "Deshaies" ] )
    , ( "Curaçao", [ "Willemstad", "Oranjestad", "Kralendijk", "Westpunt" ] )
    ]


fallbackNames : List String
fallbackNames =
    [ "Pääkallolahti"
    , "Rommisaari"
    , "Korppiluoto"
    , "Simpukkaranta"
    , "Hylkysärkkä"
    , "Papukaijaniemi"
    , "Kilpikonnaranta"
    , "Aarrelahti"
    , "Palmuranta"
    , "Majakkaniemi"
    , "Kanuunalahti"
    , "Ankkurisatama"
    , "Koralliriutta"
    , "Hainevä"
    , "Tikarinniemi"
    , "Kuunlaguuni"
    , "Delfiinilahti"
    , "Vanha linnake"
    , "Viidakkokylä"
    , "Sumuluoto"
    , "Rapusaari"
    , "Lokkiniemi"
    , "Kultakaivos"
    , "Mustanlipunlahti"
    , "Kompassiluoto"
    , "Hiekkasärkkä"
    , "Laguuni"
    ]
