#pragma once
#include "enlace.h"
#include "zancada.h"

// Continuous recovery from the last planted toe to the predicted landing.
// Local x is relative to the moving pelvis. The two end tangents cancel
// forward travel, and the vertical and pitch rates vanish at the ground.
static Arc recover(double u, double travel, double rear, double front,
                   double pitch, const Chain &leg, int side) {
  constexpr int degree = 10;
  double d = travel / degree;
  double x[] = {rear, rear - d, -.461, -.591,     -.58, -.312,
                .060, .36,      .273,  front + d, front};
  double y[] = {0, 0, .121, .115, .153, .188, .247, .196, .089, 0, 0};
  double angle[] = {pitch, pitch, 1.39, 1.48, 1.39, 1.12, .75, .27, .055, 0, 0};
  // The propulsive side carries a small bias. Braking of the lower leg
  // begins during thigh advance, well before the next ground contact.
  double bias = side == 0 ? -.006 : .006;
  for (int j = 3; j <= 7; ++j) {
    x[j] += bias + .022 * leg.flexor - .032 * leg.ham;
    y[j] += bias + .015 * leg.calf - .015 * leg.flexor;
  }
  for (int n = degree; n > 0; --n)
    for (int j = 0; j < n; ++j) {
      x[j] += u * (x[j + 1] - x[j]);
      y[j] += u * (y[j + 1] - y[j]);
      angle[j] += u * (angle[j + 1] - angle[j]);
    }
  return {u, x[0], y[0], angle[0]};
}
