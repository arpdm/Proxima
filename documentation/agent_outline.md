# Proxima World System Beta — ODD template

Maintain one model description per model version. Replace angle-bracket prompts with project values. Examples illustrate possible designs. Copy the agent card once per type and the experiment record once per experiment.

| Model identity | Value |
|---|---|
| World system ID and model version | <ID, version> |
| ODD revision, date, and owner | <revision, date, maintainer> |
| Implementation baseline | <repository, commit, configuration schema version> |
| Changes since previous baseline | <behavior changed, affected sections, compatibility with older checkpoints> |

## Overview

### 1. Purpose and patterns

**Research question.** Under what conditions can <settlement> keep <environmental quantity> within <limit> while delivering <minimum science and production> over <time horizon>?

**Scope.** <Which mechanisms, sites, and timescales does this version represent? Which questions fall outside its scope?>

| Observable pattern used to evaluate the model | Evidence or reference dataset | Predicted observable, units, and comparison method |
|---|---|---|
| <Example candidate: solar output as a function of deposited dust under fixed illumination> | <measurement source, conditions, uncertainty, or evidence still needed> | <normalized power curve and acceptable error> |

**Goal used to evaluate a policy.** <Example: maximum fractional coverage on each designated array panel ≤ 0.20 at each hourly check. Specify the surface, threshold, and aggregation rule.>

### 2. Entities, state variables, and scales

**Resolution.** <Timestep, decision cadence, spatial units and boundaries, and how the lunar day/night cycle is represented.>

**Shared environment.** <List states owned by the environment, such as lunar phase or deposited dust mass per unit area at each protected site. Identify which entities can read or change each state.>

#### Agent type card — duplicate for each type

| Field | Fill in |
|---|---|
| Type and purpose | <e.g., science rover; conducts science sorties> |
| Per-instance state and units | <e.g., stored energy [kWh], location, operating mode> |
| Type parameters and units | <e.g., battery capacity [kWh], rated driving power [kW]> |
| Observations | <source, sampling time, latency, uncertainty> |
| Actions and dependencies | <what it can request or execute; required energy, materials, or approvals> |
| Update rules | <submodel reference, code location, outputs visible to other agents> |

### 3. Process overview and scheduling

Document one complete timestep in execution order. State whether agents read a shared snapshot or can see earlier updates during the same step.

| Order | Actor and process | Reads and timing | Writes and timing |
|---|---|---|---|
| <1> | <e.g., sensor publishes reading> | <physical state and sample timestamp> | <reading available to controller> |
| <2> | <e.g., extractor requests throttle> | <latest available reading> | <requested throttle> |
| <3> | <e.g., scheduler allocates power> | <requests and available power> | <authorized actions and override reasons> |
| <4> | <e.g., environment applies executed activity> | <actual throughput and cleaning> | <new deposition, stored energy, and logged outputs> |

## Design concepts

### 4. Design concepts

| Concept | Prompt |
|---|---|
| Basic principles | Which theories, physical balances, or decision principles motivate the rules? |
| Emergence | Which settlement-level outcomes can arise from interactions? Which are directly enforced? |
| Adaptation and objectives | What can each decision-maker change, and what objective or constraint guides that change? |
| Learning and prediction | What updates with experience? What forecast is available at decision time? |
| Sensing | Who can observe which state, with what delay or error? |
| Interaction and collectives | How do agents compete, cooperate, share information, or make group decisions? |
| Stochasticity | Which processes use random draws, with which distributions and dependencies? |
| Observation | Which agent and world outputs are recorded, in what units, and at what cadence? |

Use “absent in this version” for concepts the model does not implement.

## Details

### 5. Initialization

<Describe how a new world is populated and how initial states are assigned. For a resumed world, specify how to restore the clock, agent states, pending work, policy memory, and random-generator states when applicable. Record the specific checkpoint in the experiment record.>

### 6. Input data

| External input | Source and version | Units and cadence | Mapping and missing-data rule |
|---|---|---|---|
| <e.g., illumination time series if supplied externally> | <dataset> | <units, time basis> | <site mapping, interpolation, gap handling> |

<If illumination is generated internally, describe its calculation in section 7.>

### 7. Submodels

Duplicate this row for each physical process, decision rule, or allocator. Use equations or pseudocode precise enough for someone else to implement.

| Submodel | Inputs → outputs with units | Update rule and bounds | Parameter basis | Implementation and verification |
|---|---|---|---|---|
| <e.g., extractor dust release> | <processed regolith [kg/step], release factor [kg/kg] → dust released [kg/step]> | <equation; account for any captured fraction> | <measurement, literature, calibration, or exploratory assumption> | <function, test, expected result> |

**Interactions worth checking.** <Where does released dust go? When an array is cleaned, where does removed material go? Which process debits cleaning energy? Identify how shared quantities are accounted for once.>

## Companion experiment record

Copy this section into each experiment record and reference the applicable model description.

| Field | Experiment entry |
|---|---|
| Experiment ID and question | <ID, hypothesis or comparison> |
| Model and code | <world ID, ODD revision/link, code commit> |
| Starting conditions | <checkpoint ID or initialization config, starting lunar phase> |
| Treatments and baseline | <e.g., battery capacity of 300 versus 500 kWh; specify whether initial stored energy or initial charge fraction is held fixed> |
| Controls and randomization | <fixed settings, policy version, external inputs, seeds and replications> |
| Duration and sampling | <step length, run horizon, measurement window> |
| Outcome rules | <metric, unit, threshold, per-site or aggregate evaluation, and timing> |
| Outputs and interpretation | <log IDs, result, failed evaluation patterns, uncertainty, limitations> |

**When to revise the model description.** Selecting a documented parameter value or policy belongs in the experiment record. Adding a new decision rule, changing what an agent observes, or reordering the timestep warrants an ODD revision.

**Protocol reference.** Grimm et al. (2020), *The ODD Protocol for Describing Agent-Based and Other Simulation Models*. [Paper and supplementary guidance](https://www.jasss.org/23/2/7.html)
