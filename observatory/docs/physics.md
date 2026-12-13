# Schumann resonances, from lightning to a measured peak

A lightning discharge drives an electric current for a short time. Part of the electromagnetic disturbance travels thousands of kilometres between the ground and the conducting upper atmosphere. When the field returning from a trip around Earth reinforces an earlier wave, a particular spatial pattern can build up. Earth has several such patterns. Thousands of overlapping responses produce broad spectral peaks even when the observer hears no thunder.

**A peak has a position, a height and a width.** Ask which of the three changed. On 19 February 2023 at 19:30 UTC in the [Nagycenk table](../data/nck.csv), the largest first-mode amplitude in an eleven-day extract occurred at 7.744 Hz. Its highest frequency, 8.042 Hz, occurred eight days earlier. Two blank half-hour slots precede the largest amplitude. That proximity warrants checking the instrument and does not identify a cause.

Use the [interactive globe](../#physics) to change the ideal angular degree. The colors represent opposite signs of the modeled field. The zero crossings are nodes. The pattern has no time series attached to it. For measurements, consult the station tables and the notes on their instruments below.

## 1. How a storm can excite a planetary mode

Electric fields exert force on charges. Moving charges and changing electric fields generate magnetic fields. Changes in these fields propagate, carrying energy. A short discharge contains a wide band of frequencies. In particular, the vertical current and the distance over which it transfers charge determine a lightning channel's current moment. The time integral of that current moment has units of coulomb metres and is called a charge moment change. Counting flashes captures only part of the source strength.

At extremely low frequencies (ELF), the circumference of Earth is comparable to the wavelengths. In planetary lightning studies the label ELF is often used broadly for this low-frequency region, including frequencies below 100 hertz. One hertz (Hz) means one cycle per second. The principal Schumann peaks lie around 8, 14, 21, 27 and 34 Hz. These are electromagnetic oscillations. An acoustic tone with the same number of cycles per second has a different field, speed and mechanism.

The conducting ground constrains the tangential electric field. Higher up, ultraviolet and X-ray radiation ionizes air. The resulting mobile charges give the ionosphere an electrical conductivity which depends on altitude, time, collision frequency and Earth's magnetic field. Its lower part forms a gradual reflecting and absorbing region. The effective height experienced by one field component or frequency can differ from that experienced by another. A single hard upper surface in a diagram is an approximation.

The lowest vertical waveguide family has a mainly radial electric field and horizontal magnetic field. A vertical electric antenna and two horizontal induction coils therefore observe different projections of a common electromagnetic environment. The signal depends on path, orientation and source distance. A receiver near a node of one component can still record another component.

[Price's introductory review](https://doi.org/10.3390/atmos7090116) gives the lightning context. [Bór and colleagues](https://doi.org/10.5194/hgss-11-53-2020) document electric and magnetic instrumentation in Hungary.

## 2. Deriving the ideal spherical spectrum

### From Maxwell's equations to a thin shell

Take an Earth of radius R and a concentric upper boundary at height h. Assume both surfaces are perfect conductors, h is small compared with R and the tangential wavelength, and the intervening medium is isotropic, lossless and vacuum-like. After a pulse passes, consider the homogeneous equations in a source-free part of the medium.

```
∇ × E = −∂B/∂t
∇ × B = μ₀ ε₀ ∂E/∂t
∇ · E = 0

∇ × (∇ × E) = −μ₀ ε₀ ∂²E/∂t²
∇(∇ · E) − ∇²E = −μ₀ ε₀ ∂²E/∂t²
∂²E/∂t² = c² ∇²E,     c = 1/√(μ₀ ε₀)
```

E is the electric field in volts per metre (V/m), B the magnetic flux density in tesla (T), t time in seconds. Vacuum permeability μ₀ has units of henries per metre, vacuum permittivity ε₀ farads per metre. The speed c is exactly 299,792,458 m/s in the International System of Units. The symbol ∇ denotes spatial differentiation. Curl (×) measures local circulation, divergence (·) measures net outward flow, and ∇² is the Laplacian. The partial derivative ∂ holds the other coordinates fixed.

The conductor boundary condition makes tangential E vanish on both surfaces. In the lowest vertical family, the radial field can keep one sign through the gap. Average across the gap and denote its radial electric amplitude by u. Discard radial structure and curvature corrections of the thin layer. Locally the field then obeys the two-dimensional wave equation along the surface. Equivalently, the leading radial component of the curl of the horizontal magnetic field couples to the surface gradient of the radial electric field. Applying the two curl equations successively gives the surface Laplacian below. This reduction is the physical approximation. The scalar equation is not the exact vector equation for a thick shell.

For colatitude θ (angle from the north pole) and longitude φ in radians, the surface scale factors are R and R sin θ. Two nearby points are separated along these directions by R dθ and R sin θ dφ. The small surface element is R² sin θ dθ dφ. Taking the divergence of the surface gradient therefore gives

```
∂²u/∂t² = (c²/R²) ΔΩu

ΔΩu = [1/sin θ] ∂/∂θ (sin θ ∂u/∂θ)
     + [1/sin² θ] ∂²u/∂φ².
```

Here ΔΩ is the dimensionless angular Laplacian on a unit sphere. No lightning term appears because we are finding the patterns that ring freely after excitation.

### Why n(n + 1) appears

Write u = T(t) Θ(θ) Φ(φ). Here T is a time factor, unrelated to the unit tesla. Insert this into the wave equation and divide by u. The time-dependent and angle-dependent sides must equal a constant. Write that constant as −ω² after including c²/R², and set Λ = (ωR/c)². A prime below denotes differentiation with respect to the argument of its function.

```
T″ + ω² T = 0
ΔΩ(ΘΦ) + Λ ΘΦ = 0
Φ″ + m² Φ = 0
(sin θ Θ′)′ / sin θ + [Λ − m²/sin² θ] Θ = 0.
```

The third line follows by multiplying the separated angular equation by sin² θ and isolating the longitude term. A trip around a latitude circle must reproduce the original field. The periodic functions exp(i m φ) therefore require integer azimuthal order m. The imaginary unit i satisfies i² = −1. Physical fields are the real parts of the complex expressions. The angular frequency ω is in radians per second, ω = 2πf.

Put x = cos θ. The derivative becomes d/dθ = −sin θ d/dx. For y(x) = Θ(θ) the last equation becomes

```
(1 − x²)y″ − 2xy′ + [Λ − m²/(1 − x²)]y = 0.
```

Regularity at the poles x = ±1 rules out divergent solutions. With k = |m|, take out the regular factor y = (1 − x²)^(k/2) v. Substitution gives

```
(1 − x²)v″ − 2(k + 1)xv′ + [Λ − k(k + 1)]v = 0.
```

Expand v as a sum of powers aⱼ xʲ for nonnegative integer j. Collecting the coefficient of xʲ gives

```
(j + 2)(j + 1)aⱼ₊₂ = [(j + k)(j + k + 1) − Λ]aⱼ.
```

The even and odd series proceed independently. For a regular solution at both ends, choose the parity series that terminates at some nonnegative degree J. Otherwise the solution regular at one pole has a singular branch at the other. At termination aⱼ₊₂ vanishes while aⱼ remains nonzero for j = J. Thus Λ = (J + k)(J + k + 1). Calling J + k the angular degree n gives the eigenvalue n(n + 1).

The corresponding angular functions are spherical harmonics, proportional to the associated Legendre function Pₙᵐ(cos θ) times exp(i m φ). The proportionality factor fixes normalization. At fixed n the 2n + 1 orders from −n through +n share the same frequency in a perfectly uniform sphere. The globe displays m = 0, with P₁(x) = x and P₂(x) = (3x² − 1)/2. A standing pattern has fixed nodes while its field reverses sign over half a cycle. Uneven illumination, loss and localized excitation break this simple symmetry.

For n = 0 the model gives a constant angular pattern and zero oscillation frequency. The oscillatory modes begin at n = 1. Solving Λ = (ωR/c)² gives

```
fₙ,ideal = c √[n(n + 1)] / (2πR),    n = 1, 2, 3, …
```

The square root explains why the sequence is not a series of exact integer multiples. With R = 6,371,000 m as an assumed mean radius, c/(2πR) is about 7.49 Hz. Multiplying by √2 yields **10.59 Hz** for degree one in this ideal model.

### Compare ideal and observed scales

The guide frequencies are approximate reference values supplied for this study, not estimates fitted to the acquired data. The last column gives the free-space wavelength at the guide value.

| Degree | Perfect shell (Hz) | Approximate guide (Hz) | Guide / ideal | λ₀ (km) |
|---|---:|---:|---:|---:|
| 1 | 10.59 | 7.83 | 0.739 | 38,287.7 |
| 2 | 18.34 | 14.3 | 0.780 | 20,964.5 |
| 3 | 25.94 | 20.8 | 0.802 | 14,413.1 |
| 4 | 33.49 | 27.3 | 0.815 | 10,981.4 |
| 5 | 41.02 | 33.8 | 0.824 | 8,869.6 |

The differing ratios expose the limitation of multiplying every ideal mode by one constant. The model permits n above five. Here the Spanish fitted data resolve three modes by design and the Hungarian tables contain at most three. A plotted frequency axis extending to 48 Hz cannot alone verify a sixth or seventh mode. Those assignments would require calibrated high-frequency response, estimates of peak uncertainty and rejection of local interference.

## 3. Wavelength and the real cavity

A sinusoid at fixed time repeats when its phase advances by 2π. With phase βs − ωt, distance along a path s in metres and real phase constant β in radians per metre, the repeat distance is λ = 2π/β. A fixed phase moves at vₚ = ω/β. Combining these with ω = 2πf gives λ = vₚ/f. In vacuum vₚ = c, so

```
λ₀ = c/f
λ₀(7.83 Hz) = 299,792,458 / 7.83 m ≈ 38,287,670 m.
```

The period is 1/f ≈ 0.1277 s. Earth's approximate circumference 2πR is 40,030 km. The similar lengths are useful intuition, but a wave on a sphere does not obey the one-dimensional condition of exactly one vacuum wavelength around the equator. Its angular eigenvalue and its guiding medium both matter.

### How conductivity changes propagation

In a simple homogeneous conducting material, current density Jₑ = σE. Conductivity σ is measured in siemens per metre. Current density has units of amperes per square metre. In the curl equation for B add μJₑ to the displacement-current term με ∂E/∂t, with μ and ε the local permeability and permittivity. For constant material properties and no net volume charge the same curl calculation now yields

```
∇²E = με ∂²E/∂t² + μσ ∂E/∂t.
```

For the convention E proportional to exp[i(κs − ωt)] the spatial second derivative gives −κ²E and the first time derivative gives −iωE. Hence

```
κ² = μεω² + iμσω,    κ = β + iα
β² − α² = μεω²,       2βα = μσω.
```

The real field envelope falls as exp(−αs), where α is an amplitude attenuation coefficient in inverse metres. Power in a fixed impedance decreases as exp(−2αs). With σ = 0, β = ω√(με) and α = 0 for the forward solution. Finite conductivity introduces both attenuation and phase change. Dissipated power density is Jₑ · E = σ|E|² in watts per cubic metre for real instantaneous fields.

This material example illustrates loss. An actual waveguide requires the altitude-dependent boundary response of the atmosphere and ground. In particular, air conductivity near the surface, collisions in the lower ionosphere, charged-particle density and the magnetic field influence propagation. The ionosphere can have direction-dependent conductivity. No single measured peak determines a unique conductivity profile. A frequency-dependent phase velocity is called dispersion. The speed of a narrow pulse envelope is approximately the group velocity dω/dβ in a weakly absorbing band. A standing pattern alone supplies no direct travel-time measurement.

See the [comparison of ionosphere models](https://doi.org/10.1029/2005jd006944) and [modern solar-activity modeling](https://doi.org/10.3390/atmos16060648).

## 4. Why the peaks move

| Influence | What can change | How to challenge an explanation |
|---|---|---|
| Lightning | Discharge strength, source distance, direction and distribution among continental storm regions | Compare lightning observations, both horizontal components and stations at different distances |
| Day and night | Ion production in sunlight and recombination after sunset change the lower ionosphere. Local storm activity has its own clock. | Compare the same UTC hour, local solar time and paths in sunlight |
| Season | Storm belts migrate and the illuminated fraction of a propagation path changes | Compare matching seasons across years, including both hemispheres |
| Solar flare | Ionizing radiation can change lower-ionosphere conductivity on the sunlit side rapidly | Use measured radiation arrival, illumination and event windows |
| Geomagnetic activity | Particle precipitation and changes at high latitudes can affect the cavity locally | Separate geomagnetic indices and solar wind arrival from emission time |
| Instrument or analysis | Gain drift, a moved antenna, clipping, noise removal or a different peak estimator | Inspect raw records, station logs, overlapping channels and independent fits |

A solar flare, a coronal mass ejection and a geomagnetic storm are different exposures. Flare photons take about eight minutes to reach Earth from the Sun. Earth-observed X-ray timestamps already include this journey. Plasma disturbances can arrive days later or miss Earth. A geomagnetic response also depends on the magnetic field carried by the solar wind. A same-date association can therefore miss a plausible response or confuse different mechanisms.

A global field need not be uniform. Many storms excite several angular orders at once. Changes in relative strength can move the maximum of a sum of overlapping peaks, even when every individual resonance center remains fixed. [Electromagnetic Seasons](https://doi.org/10.1029/2022jd036582) and [Solar Cycle-Modulated Deformation](https://doi.org/10.3389/feart.2021.689127) motivate simultaneous observations at several sites. In the [2026 solar-wind study](https://doi.org/10.1029/2026ea005271), the authors examine event windows around threshold-defined stream onsets. The present release checked the event catalogue metadata and does not independently reproduce their result.

## 5. What quality factor measures

Quality factor Q describes how much energy a lightly damped mode stores relative to its loss per cycle. A useful definition is

```
Q = ω₀ × (stored energy) / (mean power dissipated).
```

Stored energy in joules divided by dissipated power in watts gives seconds. Multiplying by angular frequency ω₀ in radians per second gives a dimensionless ratio. Multiplying numerator and denominator by one period yields approximately 2π times the stored energy divided by the energy lost during that cycle, provided the stored energy changes slowly.

### Derivation from decay and bandwidth

Represent one isolated mode by a generalized displacement q(t). Take its effective mass as one, so the coefficients below are normalized by that mass. A linear restoring force contributes ω₀²q. A dissipative force opposing motion contributes 2γq′, where γ is a positive amplitude decay rate in inverse seconds. A sinusoidal driving term has strength F in units of q per second squared. Its angular frequency is ω.

```
q″ + 2γq′ + ω₀²q = F cos(ωt)
```

With F = 0, insert exp(rt) and solve the quadratic r² + 2γr + ω₀² = 0. In the underdamped case γ is smaller than ω₀. The two roots are −γ ± i√(ω₀² − γ²). Thus the amplitude envelope decays as exp(−γt). The cycle-averaged stored energy is proportional to amplitude squared and decays approximately as exp(−2γt). Its loss rate equals 2γ times that energy, giving Q ≈ ω₀/(2γ).

With sinusoidal forcing, try q equal to the real part of A exp(iωt), where A is the complex amplitude. Time differentiation multiplies by iω. Rearranging gives

```
A = F / (ω₀² − ω² + 2iγω)
|A|² = F² / [(ω₀² − ω²)² + 4γ²ω²].
```

For a narrow response around ω₀, put δ = ω − ω₀ and neglect δ² relative to 2ω₀δ in the first factor. Replace ω by ω₀ in the small damping term. Then

```
|A|² ≈ [F²/(4ω₀²)] / (δ² + γ²).
```

At δ = ±γ the squared response is half its maximum. Subtracting the lower from the upper angular frequency gives Δω = 2γ. Divide by 2π to convert to Hz. With f₀ = ω₀/(2π) and Δf = Δω/(2π), the practical half-power estimate becomes

```
Q ≈ f₀ / Δf.
```

Δf is the **full** frequency width between half-power points, measured after accounting for the background. Q = f/Δf is also used directly as a spectral definition. Interpreting it as an energy lifetime assumes an isolated, nearly Lorentzian mode, slowly varying excitation, weak damping and adequate resolution. Those assumptions may be imperfect for broad, overlapping ELF peaks.

**Worked example.** An illustrative peak at 7.83 Hz with half-power crossings at 7.08 and 8.58 Hz has Δf = 1.50 Hz and Q = 5.22. Under the oscillator approximation its amplitude decay time 1/γ is about 0.212 s and its energy decay time 1/(2γ) about 0.106 s. Continuous excitation can maintain the spectrum for hours even though an individual contribution decays quickly.

### A width convention that matters in the Spanish data

The alternative [Sierra Nevada deposit](https://doi.org/10.30827/Digibug.78098) stores parameters for a sum of three Lorentzians fitted to an **amplitude** spectrum. Equation 8 of the [processing paper](https://doi.org/10.1016/j.cageo.2022.105148) gives the form

```
L(f) = b₁f + b₀ + Σⱼ Aⱼ / [1 + ((f − fⱼ)/sⱼ)²].
```

The sum runs over mode indices j from 1 to 3. L is amplitude spectral density in picotesla per square root hertz (pT/√Hz). Aⱼ is an individual component's height above its own baseline in the same units. The center fⱼ and scale sⱼ are in Hz. The intercept b₀ has units of L and the slope b₁ has units of L per Hz. This is an empirical fitting model. The amplitude Lorentzian differs in shape from the square root of the oscillator's power Lorentzian.

At f = fⱼ ± sⱼ the isolated term equals Aⱼ/2. Therefore sⱼ is the half-width at half amplitude. The [thesis](https://digibug.ugr.es/handle/10481/80703?show=full) uses both half-width and full-width language. We checked the convention by substituting the deposited arrays into the formula, evaluating the sum at each center and comparing it with the deposited amplitudes there. Over both sensors and three modes, median absolute residuals are below 0.000000001 pT/√Hz under the half-width convention. Assuming sⱼ is the full width instead gives median errors above 0.006 pT/√Hz for all six combinations. The [audit values](../data/sierra-fit-source.json) make this check reproducible.

Half power occurs at amplitude Aⱼ/√2. For the isolated fitted term, divide by Aⱼ, invert and solve

```
1 + ((f − fⱼ)/sⱼ)² = √2
|f − fⱼ| = sⱼ √(√2 − 1)
Δfₚ = 2sⱼ √(√2 − 1) ≈ 1.28719sⱼ
Q_isolated = fⱼ / Δfₚ.
```

Here Δfₚ is the isolated component's full half-power width. The resulting quantity is a **derived fit diagnostic**. Nearby modes, background terms, fit degeneracy and the choice to fit amplitudes make its connection to cavity energy decay uncertain. The [daily fit summary](../data/sierra-fit-daily.csv) takes the median of individual ratios for positive centers, amplitudes and widths among source-accepted fits. Taking the ratio of two daily medians need not give that value. On 1 March 2013 the north–south first mode had a median isolated ratio of 3.729 over the day's accepted fits, while the median total-spectrum peak lay at 7.726 Hz and the median fitted component center at 7.673 Hz.

## 6. Reading and calibrating a measurement

### From volts to magnetic field

An induction coil responds to changing magnetic flux. For N turns of area A with approximately uniform perpendicular field B⊥, Faraday's law gives an induced voltage −NA dB⊥/dt. The negative sign expresses opposition to the change. N is a count and A here is in square metres. This voltage varies with frequency even for equal magnetic amplitudes. The electronics modify it further. A ball antenna instead couples to the atmospheric electric field, predominantly the vertical component E_z in the Hungarian record. Electric amplitudes in V/m and magnetic amplitudes in T require different calibrations.

Measure the complex transfer function H(f), the recorded voltage per unit input field, including the sensor, preamplifier, filters and digitizer. If V(f) is a voltage spectrum, the field spectrum in compatible normalization is V(f)/H(f). A power spectral density requires division by |H(f)|². Phase is important for arrival direction and cross-station timing. Small |H| amplifies calibration noise on inversion. Outside a validated band, withhold physical amplitudes.

For example, at a frequency where an illustrative chain produces 2 mV per pT, a measured amplitude spectral density of 0.60 mV/√Hz corresponds to 0.30 pT/√Hz. Squaring gives 0.09 pT²/Hz. If constant across a 2 Hz band, the integrated mean-square field is 0.18 pT² and its root-mean-square value about 0.424 pT. A real peak requires integration over its measured shape. No spectrogram brightness calibration follows from this example.

### Sampling, spectra and a moving peak

At nominal sample rate fₛ = 256 samples/s, the highest unaliased frequency for an ideally band-limited signal is fₛ/2 = 128 Hz. Analog filtering must suppress higher-frequency energy before sampling. A 10-second segment contains 2,560 nominal samples, with Fourier bin spacing 0.1 Hz. Resolving a very narrow change requires considering spectral leakage and the window shape. Adding zeros samples the transform more finely without adding independent observations.

For a uniformly sampled, mean-removed signal xⱼ with M samples, define the windowed Fourier transform for bin k by

```
Xₖ = Σⱼ wⱼ xⱼ exp(−2πi jk/M),     fₖ = k fₛ/M.
```

Here j runs from 0 to M − 1, wⱼ is a dimensionless window weight and k is the bin number. A symmetric Hann window is wⱼ = [1 − cos(2πj/(M − 1))]/2. A common two-sided power spectral density (PSD) estimate is |Xₖ|² divided by fₛ times the sum of wⱼ². For a real signal, a one-sided PSD doubles positive bins except the Nyquist endpoint and leaves the zero-frequency bin unchanged. Welch's method averages periodograms from several segments to reduce variance. Overlap makes neighboring estimates dependent.

[Sierra Nevada's processing](https://doi.org/10.1016/j.cageo.2022.105148) uses ten-minute records, ten-second Hann segments and five-second overlap. In a complete record this makes 1 + (600 − 10)/5 = 119 segments. The researchers describe averaging **amplitude spectra**, filtering interference and fitting across 6.35–23.75 Hz. Averaging square roots and taking the square root of an average are different operations. Saturation, local weather, power lines and electronic noise must be examined before interpreting a bright band.

A spectrogram stacks short spectra over time. First read its time zone, frequency scale, color key and update convention. A dark strip can reflect low signal, absent measurements, a missing image, a processing mask or a future part of a rolling plot. A white region can reflect a clipped scale or broken rendering. The source's numeric records, where available, distinguish these cases more reliably than pixel intensity. An unresolved trace should stay unresolved.

### Uncertainty in frequency, amplitude and Q

The digit spacing of a printed number says little about its accuracy. Important terms include clock drift, finite integration, source variability, frequency resolution, calibration error, local interference, model choice and fit covariance. Multiple estimates from the same sensor often share these errors.

For y = f/Δf, small errors give dy ≈ df/Δf − f d(Δf)/(Δf)². Squaring and averaging centered errors gives

```
[u(Q)/Q]² ≈ [u(f)/f]² + [u(Δf)/Δf]² − 2 Cov(f,Δf)/(f Δf).
```

u denotes one standard uncertainty and Cov the covariance of the jointly estimated center and width in Hz². In the worked 7.83 Hz example, independent standard uncertainties of 0.02 Hz and 0.10 Hz give u(Q) ≈ 0.35, so report 5.22 ± 0.35 under those assumptions. A joint fit should supply the covariance when available. Strong model mismatch or overlapping peaks require a sensitivity analysis in addition to this local error estimate.

## 7. Three ways to test a claim

### A strong signal does not imply a higher frequency

On 1 March 2013, the alternative Sierra Nevada north–south fit summary reports 141 accepted marks, three missing labels, and 41 marks containing some saturated subwindows. Saturation counts overlap other categories. The sensor's peak height, fitted component center, local maximum of the total spectrum and quality ratio answer different questions. The daily strength can rise because storms become more active while a peak changes position because geometry or conductivity changed.

### A missing mark is evidence about a product

The primary Spanish spreadsheet's longest shared gap spans nominal UTC labels from 26 February 2017 at 21:50 until 30 March 2017 at 12:30, excluding the final label. Multiplying 4,552 missing labels by ten minutes gives 45,520 minutes, or 31 days 14 hours 40 minutes. The thesis mentions technical failure after February and lower data quality afterward. The exact reason at each label remains uncertain.

The [alternative deposit](../data/sierra-fit-source.json) retains timestamps for 3,603 north–south and 14,039 east–west marks missing in the primary spreadsheets. Reprocessing the same instrument is valuable for sensitivity analysis. It cannot serve as evidence of simultaneous detection by a second station. A verified global change would need independent calibrated instruments with common time support, compatible components and documented quality.

### An association requires a control

At Hornsund, monthly centering leaves a correlation of about 0.717 between the first-mode magnetic peak and regional satellite lightning flash peaks over 357 paired dates. Only 40 pairs peaked in the same 12-minute interval. Shifting the lightning series within months by one or two weeks reduces correlations to 0.054–0.124 on matched subsets. These results support covariation at daily scale for that product. They do not measure the travel time of a wave. See [the study](../reports/3-physics.md) and [challenge](../reports/4-physics.md) for uncertainty and competing explanations.

For a symbolic or calendar claim, define the dates first. Choose a measurable outcome such as first-mode frequency. Require coverage independently of that outcome. Compare against control dates with similar season and observing conditions. Check missingness as its own endpoint, control for phase when appropriate, correct for multiple tests and seek a separate record for replication. A label on a date supplies no electromagnetic coupling term in Maxwell's equations. A proposed mechanism must specify how a source current, conductivity or another physical parameter would change and what observation could falsify it.

## 8. Reading the data dictionary

| Term or field | Meaning |
|---|---|
| SR | Schumann resonance. A family of electromagnetic cavity modes excited predominantly by lightning |
| ELF | Extremely low frequency. The band label is used in the atmospheric-electromagnetics sense here |
| UTC, UT | Coordinated Universal Time and Universal Time. Deposits labeled UT are taken as UTC at their published resolution |
| NCK, HRN, SN | Nagycenk in Hungary, Hornsund in Svalbard and Sierra Nevada in Spain |
| NS, EW, E_z | North–south and east–west magnetic sensor orientations, and vertical electric field |
| MTG, WWLLN | Meteosat Third Generation and World Wide Lightning Location Network. These count different lightning phenomena |
| Hz, s, m, km | Cycles per second, second, metre and kilometre. One kilometre equals 1,000 metres |
| V, mV, T, pT | Volt, millivolt, tesla and picotesla. Milli means 10⁻³ and pico means 10⁻¹² |
| PSD, ASD | Power spectral density and amplitude spectral density. For a magnetic field these have units T²/Hz and T/√Hz |
| FWHM | Full width at half maximum. Identify whether the ordinate is amplitude or power |
| f, f₀, Δf | Frequency, resonance reference frequency and full bandwidth in Hz |
| λ₀, λ, vₚ, c | Vacuum wavelength, guided phase wavelength, phase velocity and vacuum light speed |
| π, exp, √, Σ, Δ | Circular constant about 3.14159, exponential, square root, summation and a change or difference |
| n, m, θ, φ | Angular degree and azimuthal order, colatitude and longitude. The unit m also means metre when following a dimension |
| α, β, γ | Amplitude loss per metre, phase advance per metre and amplitude loss rate per second |
| Q | Dimensionless quality factor. A data-quality flag is unrelated |
| Primary SN f1–3, p1–3, psi | Peaks of the total fitted curve in Hz, corresponding heights in pT/√Hz and band power integral in pT² by dimensions |
| Alternate SN fp, f, s, Q_isolated | Total-curve peak location, individual component center, fitted half-amplitude half-width, and derived isolated-component ratio |
| MAD | Median absolute deviation about the median. The [detector protocol](protocol.md) explains how it is scaled and when a day qualifies |

## 9. Sources and permission to reuse the measurements

The [paper list](../data/papers.json) records how closely each source was inspected. The original measurements and the explanations written for this observatory have separate provenance. The release preserves separate station products so that different processing choices remain visible.

- **Sierra Nevada.** Jesús Rodríguez-Camacho and Alfonso Salinas Extremera, [Application of Singular Spectrum Analysis](https://doi.org/10.30827/Digibug.78099) and [Notebooks to study the anomalies](https://doi.org/10.30827/Digibug.78098). Both use [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Credit the authors and source, indicate changes and use under noncommercial terms. Observatory changes include reshaping, time normalization, gap runs, medians, fitted width checks and model-based diagnostics. The separate [four-year deposit](https://doi.org/10.30827/Digibug.71563) by Alfonso Salinas Extremera uses [CC BY-NC-ND 3.0](https://creativecommons.org/licenses/by-nc-nd/3.0/). Its records remain outside the published data files.
- **Nagycenk.** Sátori, Bozóki and Prácser, [measured and modeled records](https://doi.org/10.5281/zenodo.13220677). Only measured tables enter the empirical series. Tacza and colleagues, [daily correlations](https://doi.org/10.5281/zenodo.19386232). These are derived statistics, kept separate from the frequencies. Both use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Hornsund.** Németh and colleagues, [daily SR and lightning maxima](https://doi.org/10.5281/zenodo.20330408), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [station register](../data/station-sources.json) for full credits, hashes, conventions and transformations. We normalized dates, retained missing cells, calculated comparisons and derived descriptive uncertainty.
