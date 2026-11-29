# Summary

The Technosphere is the action-space generator of the world system: it determines what the system can do (capabilities) and may do (policies) at a given time, and the reverse-policy pipeline (RL, system identification, MPC) tunes parameters inside that space.

The concept originates with Peter Haff. In the geological literature the technosphere is the set of human-built structures and artifacts that carry energy, information, and material flows, together with the social structures that operate them. It has its own dynamics and energy flows, and humans are part of it [E10].

**Proxima definition.** At time *t* the Technosphere is the tuple

**𝕋(t) = ⟨ C(t), K(t), Γ(t), Π(t), N(t) ⟩**

| Symbol | Element | Proxima realization | Code anchor |
|---|---|---|---|
| C | Component stock | Rovers, ISRU robots, printing and assembly robots, power assets, by sector | `component_templates`, sector agent lists [C] |
| K | Knowledge state | Typed science ledger and the set of unlocked technologies | `ScienceSector.total_science_cumulative` (scalar today) [C] |
| Γ | Capability graph state | Which capabilities are active, and at what maturity level | *New* |
| Π | Protocols | Active policies, their modes and parameters | `PolicyEngine` [C] |
| N | Interaction network | Power, comms, transport, and event flows between sectors and agents | `EventBus`, power allocation [C] |

**Boundary rule [H].** Two Earth estimates of technosphere mass differ by roughly 27×: about 1.1 Tt for in-use anthropogenic mass [E8] versus about 30 Tt when waste, spoil heaps, and modified land are included [E10]. The difference is definitional. Proxima adopts the narrow boundary: **𝕋 contains in-use stock only.** Waste, discarded hardware, and disturbed regolith belong to the *environment* sphere. This matters on the Moon because dust is a by-product of technosphere activity that then feeds back on it.

# References

| Ref | Citation | Status |
|---|---|---|
| E1 | Gaier, J. R. (2005). *The Effects of Lunar Dust on EVA Systems During the Apollo Missions.* NASA/TM—2005-213610. NASA Glenn Research Center | Verified |
| E2 | Calle, C. I., et al. *Active Dust Mitigation Technology for Thermal Radiators for Lunar Exploration.* Earth and Space 2010, ASCE (chapter online 2012). doi:10.1061/41096(366)2 | Verified (abstract) |
| E3 | NASA. *NASA's Dust Shield Successfully Repels Lunar Regolith on Moon* (Blue Ghost Mission 1, concluded 16 March 2025). nasa.gov/image-article/nasas-dust-shield-successfully-repels-lunar-regolith-on-moon | Verified |
| E4 | *Apollo Video Photogrammetry Estimation of Plume Impingement Effects.* arXiv:2104.07669 | Verified |
| E5 | NASA NTRS 20230012810. IEEE DERT paper on 94 GHz Doppler-radar measurement of plume-surface interaction ejecta (title paraphrased; confirm exact title before citing) | Verified (excerpt) |
| E6 | *Understanding the Effects of Geotechnical Properties on Viscous Erosion Rate from Plume Surface Interactions.* arXiv:2504.06944 | Verified (excerpt) |
| E7 | NASA Lunar Surface Innovation Consortium. *Dust Characterization Needs for Dust Mitigation* (DAP 2023 slides). impact.colorado.edu/dap/2023 | Verified (slides; presentation, not peer-reviewed) |
| E8 | Elhacham, E., Ben-Uri, L., Grozovski, J., Bar-On, Y. M., & Milo, R. (2020). Global human-made mass exceeds all living biomass. *Nature*, 588, 442–444. doi:10.1038/s41586-020-3010-5 | Verified |
| E9 | Krausmann, F., Wiedenhofer, D., Lauk, C., Haas, W., Tanikawa, H., Fishman, T., Miatto, A., Schandl, H., & Haberl, H. (2017). Global socioeconomic material stocks rise 23-fold over the 20th century and require half of annual resource use. *PNAS*, 114(8), 1880–1885. doi:10.1073/pnas.1613773114 | Verified |
| E10 | Zalasiewicz, J., Williams, M., Waters, C., et al. Scale and diversity of the physical technosphere: a geological perspective. *The Anthropocene Review* (online 2016), with P. Haff as co-author | Verified via institutional summaries; confirm volume and pages before citing |
