// Sagittal swing between two ground contacts. Distances in metres, pitch
// in radians. Shape-preserving Hermite segments, parameterized by swing time.
struct Arc {
  double t, x, lift, pitch;
};
static Arc flightCurve(double u, double stride, double effort, double sprint,
                       double support) {
  double rear = -stride * support - (.015 + .049 * sprint) * effort;
  double front = stride * support - (.015 + .049 * sprint) * effort;
  double toe = .72 + .31 * sprint;
  double pivot = .136 * (1 - cos(toe * effort)) + .029 * sin(toe * effort);
  Arc knots[] = {
      {0, rear + pivot, 0, toe},
      {.14, -.43 - .235 * sprint, .024 + .135 * sprint, 1.16 + .19 * sprint},
      {.30, -.51 - .02 * sprint, .058 + .282 * sprint, 1.20 + .13 * sprint},
      {.47, -.40 + .183 * sprint, .184 + .176 * sprint, .91 + .12 * sprint},
      {.62, -.17 + .325 * sprint, .192 + .113 * sprint, .41 + .12 * sprint},
      {.78, .11 + .286 * sprint, .055 + .102 * sprint, .045},
      {.87, .247 + .16 * sprint, .014 + .101 * sprint, -.095},
      {1, front, 0, 0}};
  int i = 0;
  while (i < 6 && u > knots[i + 1].t)
    ++i;
  double h = knots[i + 1].t - knots[i].t, a = (u - knots[i].t) / h;
  auto curve = [&](double Arc::*field) {
    auto slope = [&](int j) {
      return (knots[j + 1].*field - knots[j].*field) /
             (knots[j + 1].t - knots[j].t);
    };
    auto tangent = [&](int j) {
      if (j == 0 || j == 7)
        return field == &Arc::x ? -stride * (1 - 2 * support) : 0.;
      double l = slope(j - 1), r = slope(j);
      return l * r > 0 ? 2 * l * r / (l + r) : 0.;
    };
    return knots[i].*field +
           (knots[i + 1].*field - knots[i].*field) * a * a * (3 - 2 * a) +
           h * a * (1 - a) * ((1 - a) * tangent(i) - a * tangent(i + 1));
  };
  return {u, curve(&Arc::x), curve(&Arc::lift), curve(&Arc::pitch)};
}
