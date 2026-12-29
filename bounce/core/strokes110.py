import math


def lines(op):
    if op == "mark":
        return [((-0.4, 0.4), (0.4, -0.4)), ((0.4, 0.4), (-0.4, -0.4))]
    if op == "draw":
        points = [
            (0.23 * math.sin(i * math.pi / 4), 0.23 * math.cos(i * math.pi / 4) + 0.22)
            for i in range(5, 14)
        ]
        points.extend([(0, -0.43), (0.23, -0.43), (0.23, -0.28)])
        return list(zip(points, points[1:]))
    return [((-0.56, 0), (0.56, 0))]
