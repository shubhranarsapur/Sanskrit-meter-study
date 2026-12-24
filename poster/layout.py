# Poster geometry in millimetres (A1 portrait, 594 x 841). Shared by the figure and poster scripts.
W, H = 594, 841
X = [25, 210, 395]          # three columns, 175 wide, 10 gap
CW = 175
FULLW = 545
BORDER_COLOUR = "DCEFE0"    # placeholder: template's light green; change to your school colour
# vertical positions
TITLE_Y, TITLE_H = 16, 40
DIV1_Y = 61
A_Y, A_H = 67, 104          # abstract / introduction / hypothesis
M_Y, M_H = 175, 62          # method
C_Y = 241                   # figure row C
FIG_H, CAP_H = 142, 16
D_Y = C_Y + FIG_H + CAP_H + 4
E_Y = D_Y + FIG_H + CAP_H + 4
E_FIG_H = 134
REF_Y = E_Y + E_FIG_H + CAP_H + 6
FOOT_DIV_Y = 788
