module Dice exposing (Config, faceTurn, pips, view)

{-| A six-sided die drawn as a CSS 3D cube.

Six faces carry the pips of `pips`; opposite faces sum to 7 (1 front, 6 back,
2 top, 5 bottom, 3 right, 4 left). `view` turns the cube so the face `value`
looks at the viewer, adding `throws` extra tumbles so every throw spins to a
new orientation; the CSS transition (see `dice.css`) animates it while
`rolling` is set. The die is only a picture; the page wraps it in its own
drag handle.

-}

import Html exposing (Html, div, span)
import Html.Attributes exposing (attribute, class, style)


type alias Config =
    { value : Int
    , rolling : Bool
    , throws : Int
    }


{-| Pip centres as percentages of the die face, for a face value 1..6.
Values outside 1..6 are clamped.
-}
pips : Int -> List ( Int, Int )
pips value =
    let
        lo =
            25

        mid =
            50

        hi =
            75
    in
    case clamp 1 6 value of
        1 ->
            [ ( mid, mid ) ]

        2 ->
            [ ( lo, lo ), ( hi, hi ) ]

        3 ->
            [ ( lo, lo ), ( mid, mid ), ( hi, hi ) ]

        4 ->
            [ ( lo, lo ), ( hi, lo ), ( lo, hi ), ( hi, hi ) ]

        5 ->
            [ ( lo, lo ), ( hi, lo ), ( mid, mid ), ( lo, hi ), ( hi, hi ) ]

        _ ->
            [ ( lo, lo ), ( hi, lo ), ( lo, mid ), ( hi, mid ), ( lo, hi ), ( hi, hi ) ]


{-| Cube rotation (degrees about X and Y) that shows a face to the viewer.
-}
faceTurn : Int -> ( Int, Int )
faceTurn value =
    case clamp 1 6 value of
        1 ->
            ( 0, 0 )

        2 ->
            ( -90, 0 )

        3 ->
            ( 0, -90 )

        4 ->
            ( 0, 90 )

        5 ->
            ( 90, 0 )

        _ ->
            ( 0, 180 )


view : Config -> Html msg
view config =
    let
        face =
            clamp 1 6 config.value

        ( rx, ry ) =
            faceTurn face

        ( tiltX, tiltY ) =
            if config.rolling then
                ( "-30", "30" )

            else
                ( "0", "0" )

        -- Extra whole turns per throw, so each throw tumbles to a new angle.
        tumbleX =
            rx + 720 * config.throws

        tumbleY =
            ry + 360 * config.throws + 360 * modBy 2 (config.throws * face)

        -- pips sit on the flat part of the face (inset by the rounding), so
        -- map the 25/50/75 grid of the whole side onto it
        onFlat p =
            String.fromFloat ((toFloat p - roundPct) / (100 - 2 * roundPct) * 100) ++ "%"

        pip ( x, y ) =
            span
                [ class "die__pip"
                , style "left" (onFlat x)
                , style "top" (onFlat y)
                ]
                []

        side n =
            div [ class ("die__face die__face--" ++ String.fromInt n) ] (List.map pip (pips n))
    in
    div
        [ class
            (if config.rolling then
                "die die--rolling"

             else
                "die"
            )
        , attribute "role" "img"
        , attribute "aria-label" ("Noppa: " ++ String.fromInt face)
        ]
        [ div [ class "die__shadow" ] []

        -- the view holds the perspective and draws the ink outline around the
        -- whole cube (a filter here keeps the cube itself in 3D)
        , div [ class "die__view" ]
            [ div
                [ class "die__cube"
                , style "transform"
                    -- always four rotations, so CSS can interpolate between any two
                    -- poses. While rolling the tilt reads as 3D; at rest it is zero,
                    -- so the result face sits square to the viewer.
                    (("rotateX(" ++ tiltX ++ "deg) rotateY(" ++ tiltY ++ "deg) ")
                        ++ "rotateX(" ++ String.fromInt tumbleX ++ "deg) rotateY(" ++ String.fromInt tumbleY ++ "deg)")
                ]
                (roundedBody ++ List.map side (List.range 1 6))
            ]
        ]


{-| How round the die is: the rounding radius as a percentage of its side.
-}
roundPct : Float
roundPct =
    10


{-| The rounded body of the die (`R` = `--die-r`, `h` = `--die-half`): an
inner box filling the middle, 12 rounded edges (each a quarter cylinder of
radius R made of 4 tangent strips) and 8 rounded corners (each a sphere of
radius R made of 4 discs: three axis planes and one facing the corner, so a
corner-on view is a true circle). The flat faces (with the pips) are inset by
R, so the die is a real rounded cube, solid from every angle.
-}
roundedBody : List (Html msg)
roundedBody =
    let
        -- h - R: the distance from the centre to an edge's axis
        inner =
            "(var(--die-half, 3.375rem) - var(--die-r, 0.675rem))"

        at sign =
            "calc(" ++ inner ++ " * " ++ String.fromInt sign ++ ")"

        -- inner coordinate plus R times a component of the outward normal
        offset sign n =
            "calc(" ++ inner ++ " * " ++ String.fromInt sign ++ " + var(--die-r, 0.675rem) * " ++ String.fromFloat n ++ ")"

        deg a =
            String.fromFloat (a * 180 / pi) ++ "deg"

        centred =
            " translate(-50%, -50%)"

        piece cls transform =
            div [ class ("die__body " ++ cls), style "transform" transform ] []

        angles =
            -- 4 strips tangent at the middle of 4 equal slices of 90 degrees
            List.map (\k -> (toFloat k + 0.5) * pi / 8) (List.range 0 3)

        signs =
            [ -1, 1 ]

        -- edges along X: at y = sy(h-R), z = sz(h-R); normal (0, sy cos a, sz sin a)
        edgesX =
            List.concatMap
                (\sy ->
                    List.concatMap
                        (\sz ->
                            List.map
                                (\a ->
                                    let
                                        ny =
                                            toFloat sy * cos a

                                        nz =
                                            toFloat sz * sin a
                                    in
                                    piece "die__edge die__edge--x"
                                        ("translate3d(0, " ++ offset sy ny ++ ", " ++ offset sz nz ++ ") rotateX(" ++ deg (atan2 -ny nz) ++ ")" ++ centred)
                                )
                                angles
                        )
                        signs
                )
                signs

        -- edges along Y: at x = sx(h-R), z = sz(h-R); normal (sx cos a, 0, sz sin a)
        edgesY =
            List.concatMap
                (\sx ->
                    List.concatMap
                        (\sz ->
                            List.map
                                (\a ->
                                    let
                                        nx =
                                            toFloat sx * cos a

                                        nz =
                                            toFloat sz * sin a
                                    in
                                    piece "die__edge die__edge--y"
                                        ("translate3d(" ++ offset sx nx ++ ", 0, " ++ offset sz nz ++ ") rotateY(" ++ deg (atan2 nx nz) ++ ")" ++ centred)
                                )
                                angles
                        )
                        signs
                )
                signs

        -- edges along Z: at x = sx(h-R), y = sy(h-R); normal (sx cos a, sy sin a, 0)
        edgesZ =
            List.concatMap
                (\sx ->
                    List.concatMap
                        (\sy ->
                            List.map
                                (\a ->
                                    let
                                        nx =
                                            toFloat sx * cos a

                                        ny =
                                            toFloat sy * sin a
                                    in
                                    piece "die__edge die__edge--z"
                                        ("translate3d(" ++ offset sx nx ++ ", " ++ offset sy ny ++ ", 0) rotateZ(" ++ deg (atan2 nx -ny) ++ ") rotateX(90deg)" ++ centred)
                                )
                                angles
                        )
                        signs
                )
                signs

        -- corners: spheres of radius R at (sx, sy, sz)(h-R)
        corners =
            List.concatMap
                (\sx ->
                    List.concatMap
                        (\sy ->
                            List.concatMap
                                (\sz ->
                                    let
                                        centre =
                                            "translate3d(" ++ at sx ++ ", " ++ at sy ++ ", " ++ at sz ++ ")"

                                        d =
                                            sqrt 3

                                        ( nx, ny, nz ) =
                                            ( toFloat sx / d, toFloat sy / d, toFloat sz / d )
                                    in
                                    [ piece "die__corner" (centre ++ centred)
                                    , piece "die__corner" (centre ++ " rotateX(90deg)" ++ centred)
                                    , piece "die__corner" (centre ++ " rotateY(90deg)" ++ centred)
                                    , piece "die__corner"
                                        (centre ++ " rotateY(" ++ deg (atan2 nx nz) ++ ") rotateX(" ++ deg (asin -ny) ++ ")" ++ centred)
                                    ]
                                )
                                signs
                        )
                        signs
                )
                signs

        -- an inner box (h - R/3 from the centre) behind everything, so no
        -- view can see through between the pieces
        box =
            List.map
                (\t -> piece "die__box" (t ++ " translateZ(calc(var(--die-half, 3.375rem) - var(--die-r, 0.675rem) / 3))" ++ centred))
                [ "", "rotateY(180deg)", "rotateY(90deg)", "rotateY(-90deg)", "rotateX(90deg)", "rotateX(-90deg)" ]
    in
    box ++ edgesX ++ edgesY ++ edgesZ ++ corners
