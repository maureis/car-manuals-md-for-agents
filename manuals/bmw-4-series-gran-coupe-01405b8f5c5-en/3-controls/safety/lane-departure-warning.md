---
title: "Lane Departure Warning"
part: "Controls"
section: "Safety"
pages: [194, 197]
---

📚 [Index](../../INDEX.md) › [Controls](../README.md) › [Safety](README.md) · pages 194–197

| ⬅️ Previous | Next ➡️ |
|:---|---:|
| [Evasion Assistant](evasion-assistant.md) | [Lane Change Warning](lane-change-warning.md) |

<a id="page-194"></a>

# Lane Departure Warning

## Principle

The Lane Departure Warning issues a warning if the vehicle leaves the road or its driving lane.

## General

![Detection range on a road with lane boundaries](figures/p194-1-detection-range-on-a-road-with-lane-boundaries.webp)

Sensors detect the traffic situation in their detection range.

The system issues a warning starting at a minimum speed. The minimum speed is country-specific and displayed on the control display.

Various warning functions of the system help the driver to keep the vehicle in the driving lane.

The system does not issue a warning if the driver indicates in the corresponding direction before exiting the driving lane.

## Safety information

> [!CAUTION]
> **WARNING**
>
> The system does not relieve you of your personal responsibility to assess the course of the road and the traffic situation. There is a risk of accident, danger of injury and danger of material damage. Adapt your driving style to the traffic conditions. Observe the traffic situation and intervene actively if the situation warrants it. In the event of a warning, do not move the steering wheel unnecessarily abruptly.

> [!CAUTION]
> **WARNING**
>
> Displays and warnings do not relieve you of your personal responsibility. System limits can mean that warnings or system responses are not issued or are issued too late, incorrectly or for no reason. There is a risk of accident, danger of injury and danger of material damage. Adapt your driving style to the traffic conditions. Observe the traffic situation and intervene actively if the situation warrants it.

## Operating requirement

The lane boundary must be detected by the camera in order for the Lane Departure Warning to be active.

The areas of the sensors must be clean and clear.

## Sensors

The system is controlled by the camera behind the windscreen.

## Turning the Lane Departure Warning on/off

### Switching on the system automatically

Depending on the national-market version, the system is automatically active after every time the car is driven off.

### Switching the system on manually

The system is activated when the warning time is set.

For further information:

Setting the warning time, see [page 195](lane-departure-warning.md#page-195).

<a id="page-195"></a>

### Switching the system off manually

Depending on the equipment and national-market version, the switch-off must be confirmed successively on the control display.

1. ![Apps menu icon](figures/p195-1-apps-menu-icon.webp) Apps menu
2. "Vehicle"
3. "Driving settings"
4. "Driver assistance"
5. "Safety and warnings"
6. "Lane departure warning"
7. "Off"

## Setting the Lane Departure Warning

### Setting the warning time

1. ![Apps menu icon](figures/p195-2-apps-menu-icon.webp) Apps menu
2. "Vehicle"
3. "Driving settings"
4. "Driver assistance"
5. "Safety and warnings"
6. "Lane departure warning"
7. Select the desired setting.
   - "Early"
   - "Medium"
   - "Reduced"

     Some warnings are suppressed depending on the situation, for instance when intentionally driving over driving lane lines in bends or with dynamic overtaking without use of a turn indicator.

### Adjusting the strength of the steering wheel vibration

1. ![Apps menu icon](figures/p195-3-apps-menu-icon.webp) Apps menu
2. "Vehicle"
3. "Driving settings"
4. "Driver assistance"
5. "Feedback via steering wheel"
6. "Vibration intensity"
7. Select the desired setting.

The setting is applied to all collision warning systems.

### Depending on the national-market version: Switch steering intervention on/off

1. ![Apps menu icon](figures/p195-4-apps-menu-icon.webp) Apps menu
2. "Vehicle"
3. "Driving settings"
4. "Driver assistance"
5. "Safety and warnings"
6. "Lane departure warning"
7. "Steering intervention"

Depending on the national-market version, steering intervention is automatically active whenever you drive off.

## Display on instrument cluster

Depending on the equipment and national-market version, different system statuses are displayed in the instrument cluster.

| Icon | Meaning |
|---|---|
| ![Green lane departure indicator](figures/p195-5-green-lane-departure-indicator.webp) | The indicator light flashes green: The system actively issues a warning. If necessary, the system performs a steering intervention. |
| ![Yellow lane departure warning light](figures/p195-6-yellow-lane-departure-warning-light.webp) | The indicator light is illuminated yellow: Functional limitation detected, for example due to low sun or system failure. It is possible to continue driving. Where applicable, observe the information from Check Control messages. |
| ![Yellow lane departure warning light](figures/p195-7-yellow-lane-departure-warning-light.webp) | The indicator light flashes yellow: A warning is issued actively. The system does not carry out any steering interventions. |

<a id="page-196"></a>

| Icon | Meaning |
|---|---|
| ![Grey lane departure indicator](figures/p196-1-grey-lane-departure-indicator.webp) | The indicator light is illuminated grey: The system is switched off or automatically deactivated, for example because DSC OFF is activated. |
| ![Grey lane departure indicator](figures/p196-2-grey-lane-departure-indicator.webp) | The indicator light flashes grey: A warning is issued actively. The system does not carry out any steering interventions. |

Depending on vehicle equipment and national-market version, the information from the system in Assisted View is displayed on the instrument cluster.

For further information:

Assisted View, see [page 160](../displays/assisted-view.md#page-160).

## Warning function

### General

Depending on the situation and speed, the Lane Departure Warning system has a variety of warning functions:

- Indicator lights in the instrument cluster.
- Steering wheel vibration.
- Steering intervention.
- Acoustic warning.

### Steering wheel vibration

If the vehicle leaves the driving lane and a lane boundary is detected, the steering wheel vibrates depending on the steering wheel vibration setting.

If the turn indicator is switched on in the corresponding direction before changing lanes, no warning is issued.

### Steering intervention

Depending on the national-market version and equipment: If a lane boundary is crossed in the speed range up to 210 km/h, 130 mph, the system may respond with an active steering intervention in addition to the steering wheel vibration. The system is helping the driver keep the vehicle in the driving lane. Steering intervention can be felt at the steering wheel, and can be overridden manually at any time.

A light is displayed in the instrument cluster when there is an active steering intervention.

For example steering intervention is suppressed in the following situations:

- If the vehicle is accelerating rapidly or braking heavily.
- When indicating.
- If the hazard warning lights are switched on.
- In driving situations with high driving dynamics.
- When Dynamic Stability Control is regulating the driving stability.
- Directly after a steering intervention by the vehicle systems.
- When actively weaving back to your own lane after overtaking.

### Cancellation of the warning

For example, the warning or an active steering intervention is cancelled in the following situations:

<a id="page-197"></a>

- Automatically after a few seconds.
- On returning to the correct lane.
- If the vehicle is accelerating rapidly or braking heavily.
- If the hazard warning lights are switched on.
- When indicating.
- When Dynamic Stability Control is regulating the driving stability.
- While Dynamic Stability Control is disabled.
- Directly after a steering intervention by the vehicle systems.
- With manual steering intervention.
- Possibly when another driver assistance system is activated.
- No lane boundary detected.
- When the system limits are reached.

### Warning signal

An acoustic warning sounds if the driver does not steer themselves after the Lane Departure Warning system has performed active steering interventions several times within three minutes.

- A short acoustic warning sounds after the second steering intervention.
- An extended acoustic warning sounds after the third steering intervention.

A Check Control message is also displayed.

The warning signal and Check Control message advise to pay closer attention to the lane.

The extended acoustic warning is interrupted if the driver takes control of the steering.

### In trailer operation

If the trailer socket is occupied or the trailer operation is activated, for example during operation with a trailer, no steering intervention takes place.

For further information:

Driving with a trailer or rear carrier, see [page 317](../../4-driving-hints/trailer-and-rear-carrier.md#page-317).

## System limits

### General

Follow the limits of the system in the chapter Collision warning systems.

### Functional limitations

The system may have restricted functionality in situations such as the following:

- When there are missing, worn, poorly visible, merging/separating or ambiguous lane boundaries, for example in areas where there are roadworks.
- With lane boundaries that are covered in snow, ice, dirt or water.
- In tight corners or on narrow roads.
- With lane boundaries that are not white.
- With lane boundaries that are covered by objects.
- If the vehicle is too close to the vehicle ahead.
- Up to 10 seconds after switching on drive-ready state using the Start/Stop button.
- When Dynamic Stability Control is restricted or disabled.

A Check Control message may be displayed if functionality is restricted. Depending on the national-market version, a yellow indicator light is also illuminated.

---

| ⬅️ Previous | ⬆️ Top | Next ➡️ |
|:---|:---:|---:|
| [Evasion Assistant](evasion-assistant.md) | [Top](#lane-departure-warning) | [Lane Change Warning](lane-change-warning.md) |
