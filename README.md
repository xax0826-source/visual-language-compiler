# Document

## Project description

I started this project because I think it is hard for an AI to draw on what people have learned about art when its basic unit is a pixel. I designed this language as a foundation for AI that can learn from human knowledge in the field of arts and the basic units of the language be designed as shapes that people can understand.

Also, I want to introduce layer level which is simlar to the layers used in digital painting, which could separate the large, simplified shapes that describe the whole subject from its smaller details.

I also want to introduce compiler package which each compiler package defining a set of a kind of art style. In this design, every painting can pass the compiler package is in that style.

So I design this language and the compiler.
## Code explanation

`layers.py` handles the matching of curly braces and tracks the hierarchical depth of various components within the source code. 
`lexer.py` converts text into tokens while recording their positions. 
`parser.py` utilizes the classes defined in 
`syntax_tree.py` to construct a syntax tree—comprising elements, groups, and references—and reports errors when they are encountered. 
`compiler.py` passes the parsed syntax tree to the selected package. 
`cube.py` collects nine line segments, analyzes how their endpoints are connected, and groups these edges by their orientation. It then validates parallel edges and vanishing points against the rules of two-point and three-point perspective. This process verifies whether the structure represents a cube in either two-point or three-point perspective (though the check is not strictly precise; rectangular parallelepipeds may also pass).

## Instructions for use

1. In IDLE, open `run_idle.py` and choose Run > Run Module (F5).
2. Enter `0` to check the source language or `cube` to also run the cube-compiler.
3. Type or paste some code base on following language rules. Enter `end` on a line by itself when the source is complete.
4. Enter one of the listed layer numbers. Text outside braces is at layer `0`, and each nested pair of braces increases the layer number by one. 

If the check fails, the program will prints the reason. Run the program again to check another input.

### Language Rules

#### Operators

| Symbol | Name | Meaning |
| --- | --- | --- |
| `+` | Add | Adds up light energy, making overlapping areas brighter. |
| `-` | Subtract | Subtracts the color components, making overlapping areas darker. |
| `*` | Multiply | Simulates light being absorbed by a medium. |
| `/` | Divide | The inverse of Multiply, used for color correction or brightening. |
| `>` | Over | When base A completely covers the background, B on the right covers A on its left according to its own opacity. |
| `&` | Mask | Keeps the color of A, and uses the coverage of B to limit the visible area of A. |
| `\` | Difference | Removes the area of A that B covers. |
| `~` | Interpolation | Smoothly transitions between two images or two colors. |
| `^` | Difference | Extracts the color difference between two images. |

#### Grammar rules

R01  source → figure
R02  figure → element | composition group | element reference

R03  composition group → binary operator "(" figure later item* ")"
     When the operator is "~", the group has exactly two figures, written as ~(A B).
R04  later item → figure | explicit item
R05  explicit item → "(" binary operator figure ")"

R06  element → "(" element variable name shape parameters color opacity ")"
R07  shape parameters → polygon parameters | line parameters | rectangle parameters | equilateral triangle parameters
R08  polygon parameters → midpoint vertex sequence
R09  vertex sequence → "(" vertex offset+ ")"
R10  midpoint → coordinate pair
R11  vertex offset → coordinate pair
R12  coordinate pair → "(" number number ")"

R13  line parameters → "line" start point end point line width
     start point → coordinate pair
     end point → coordinate pair
     line width → positive number

R14  rectangle parameters → "rectangle" midpoint width height
     width → positive number
     height → positive number

R15  equilateral triangle parameters → "equilateral_triangle" centroid side length
     centroid → coordinate pair
     side length → positive number

R16  element reference → element variable name
R17  element variable name → identifier
R18  binary operator → "+" | "-" | "*" | "/" | ">" | "&" | "\" | "^" | "~"
R19  color → "#" hex digit{6}
R20  opacity → number

R21  The outermost text is layer 0; every pair of braces {} nested inside makes its content one layer deeper.



## Examples

### Print the source at layer 1

Enter `0`, paste the source below, then enter `end`.

```text
>(
  (a rectangle (0 0) 8 4 #224466 1)
  {
    (b equilateral_triangle (1 0) 2 #FF9900 0.8)
  }
)
```

At the layer prompt, enter `1`. The program prints the triangle at that depth.

```text
Please select a layer (0, 1):
    (b equilateral_triangle (1 0) 2 #FF9900 0.8)
```

### Print the source inside nested braces

Enter `0`, paste the source below, and enter `end`. The inner brace pair puts the triangle at layer `2`.

```text
~(
  (a rectangle (0 0) 8 4 #224466 1)
  {
    >(
      (b rectangle (0 0) 4 2 #FFFFFF 0.4)
      {
        (c equilateral_triangle (1 0) 2 #FF9900 0.8)
      }
    )
  }
)
```

At the layer prompt, enter `2`.

```text
Please select a layer (0, 1, 2):
        (c equilateral_triangle (1 0) 2 #FF9900 0.8)
```

### Check an unmatched opening brace

Enter `0`, paste the source below, and enter `end`.

```text
{
  (a rectangle (0 0) 8 4 #224466 1)
```

The program reports the location of the unmatched opening brace.

```text
Error: R21 - Opening brace { has no matching closing brace. (line 1, column 1)
```

### Run the approximate cube check

Enter `cube`, paste the source below, and then enter `end`.

```text
>(
  (l1 line (195.29137321 122.96277969) (238.38524315 145.42093374) 1 #315D87 1)
  (l2 line (238.38524315 145.42093374) (207.32926275 175.52441682) 1 #315D87 1)
  (l3 line (207.32926275 175.52441682) (165.72805167 155.90140563) 1 #315D87 1)
  (l4 line (165.72805167 155.90140563) (195.29137321 122.96277969) 1 #315D87 1)
  (l5 line (238.38524315 145.42093374) (233.51980622 112.66945908) 1 #315D87 1)
  (l6 line (233.51980622 112.66945908) (193.96168858 90.74021084) 1 #315D87 1)
  (l7 line (193.96168858 90.74021084) (195.29137321 122.96277969) 1 #315D87 1)
  (l8 line (165.72805167 155.90140563) (166.89310868 122.96277969) 1 #315D87 1)
  (l9 line (166.89310868 122.96277969) (193.96168858 90.74021084) 1 #315D87 1)
)
```

Select layer `0` to print the full nine-edge source. The first lines of the output are shown below.

```text
Please select a layer (0):
>(
  (l1 line (195.29137321 122.96277969) (238.38524315 145.42093374) 1 #315D87 1)
```

For a failing input, enter `cube` and paste the single line below, followed by `end`.

```text
(a line (0 0) (1 1) 1 #315D87 1)
```

The program prints this message.

```text
Error: Use nine line elements to draw one cube.
```

## Reflections

**Main challenge.** The cube compiler package challenge me most. The difficulty was finding the algorithm and implementing it, which find a way to check how the nine edges connect, group them by direction, and decide whether they follow two-point or three-point perspective.

**Future improvements.** I would like to use this language to train an AI and then use that AI to help write compiler packages. I also want to explore some better ways to structure the language.
