// Reduced vertical leg spring. Normal reactions are in body weights,
// vertical state in SI. Activation is gated by actual sole contact.
struct Suspension {
  double z = .886, vz = .34, lean = 0, leanRate = 0, shift = 0, shiftRate = 0;
  double supportTime = 0, request = 0, extension = 0, stored = 0;
  void advance(double *force, double speed, double brake) {
    constexpr double gravity = 9.81, mass = 80;
    double fast = smooth((speed - 2.7) / 3.95);
    double rest = .912 - .017 * fast - .026 * brake;
    double stiffness = 42 + 10 * fast;
    double activation = force[0] + force[1];
    double compression = max(0., rest - z);
    // Active preload, elastic return and viscous damping. Unilateral support.
    double response = clamp(.813 + .122 * fast +
                                (stiffness * compression - 3.2 * vz) / gravity,
                            0., 1.55);
    for (int i = 0; i < 2; i++)
      force[i] *= response;
    stored = .5 * mass * stiffness * compression * compression * activation;
    double normal = force[0] + force[1];
    supportTime += dt * normal;
    vz += dt * gravity * (normal - 1);
    z += dt * vz;
    // Damped pelvic response to asymmetric load. Start unloading before toe
    // off.
    double bias = (force[0] - force[1]) / (1. + .42 * normal);
    shiftRate += dt * (360 * (.024 * bias - shift) - 24 * shiftRate);
    shift += dt * shiftRate;
    leanRate += dt * (126 * (request - lean) - 18 * leanRate);
    lean += dt * leanRate;
    extension += dt * 28 * (min(1., normal * .55) - extension);
  }
};
