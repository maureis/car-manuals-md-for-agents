---
title: "Emergency Driving Stop System"
part: "4 Driving"
section: "4-5. Using the driving support systems"
pages: [294, 296]
---

📚 [Index](../../INDEX.md) › [4 Driving](../README.md) › [4-5. Using the driving support systems](../README.md#4-5-using-the-driving-support-systems) · pages 294–296

| ⬅️ Previous | Next ➡️ |
|:---|---:|
| [Cruise control](cruise-control.md) | [Speed limiter](speed-limiter.md) |

<a id="page-294"></a>

# Emergency Driving Stop System

**The emergency driving stop system is a system which automatically decelerates and stops the vehicle within its lane if the driver becomes unable to continue driving the vehicle, such as if they have suffered a medical emergency, etc.**

**During LTA (Lane Tracing Assist) control, if the system does not detect driving operations, such as if the driver is not holding the steering wheel, and determines the driver is not responsive, the vehicle will be decelerated and stopped within its current lane to help avoid a collision or reduce the impact of a collision.**

> [!CAUTION]
> **WARNING**
>
> #### For safe use
>
> - Driving safely is solely the responsibility of the driver. Pay careful attention to the surrounding conditions in order to ensure safe driving. The emergency driving stop system is designed to provide support in an emergency where it is difficult for the driver to continue driving, such as if they have had a medical emergency. It is not designed to support driving while drowsy or in poor physical health, or inattentive driving.
> - Although the emergency driving stop system is designed to decelerate the vehicle within its lane to help avoid or help reduce the impact of a collision if the system determines that it is difficult for the driver to continue driving, its effectiveness may change according to various conditions. Therefore, it may not always be able to achieve the same level of performance. Also, if the operating conditions are not met, this function will not operate.
> - After the emergency driving stop system operates, if driving becomes possible again, immediately begin driving again or, if necessary, park the vehicle on the shoulder of the road and set a warning reflector and flare to warn other drivers of your stopped vehicle.
> - After this system operates, passengers should attend to the driver as necessary and take appropriate hazard prevention measures, such as moving to a place where safety can be ensured, such as the shoulder of the road or behind a guardrail.
> - This system detects the condition of the driver through the operation of the steering wheel. This system may operate if the driver is aware but intentionally and continuously does not operate the vehicle. Also, the system may not operate if it cannot determine that the driver is not responsive, such as if they are leaning on the steering wheel.
> - Situations in which the driver monitor may not operate properly: →[P.248](driver-monitor.md#page-248)

## Summary of the system

<a id="page-295"></a>

Operation of this system is separated into 4 control states. Through control state “warning phase 1” and “warning phase 2”, the system determines if the driver is aware and responsive while outputting a warning and controlling the vehicle speed. If the system determines the driver is not responsive, it will operate in control state “deceleration stop phase” and “stop hold phase” and decelerate and stop the vehicle. It will then operate continuously in “stop hold phase”.

### Operating conditions

This system operates when all of the following conditions are met:

- When the LTA is on
- When the vehicle speed is approximately 50 km/h (30 mph) or more

### Operation cancelation conditions

In the following situations, system operation will be canceled:

- When LTA control has been canceled (the LTA switch has been pressed, etc.)
- When the dynamic radar cruise control has been canceled
- When driver operations are detected (the steering wheel is held, the brake pedal, accelerator pedal, parking brake, hazard light switch, or turn signal lever is operated)
- When the driving assist switch is pressed while in the stop and hold phase
- When the power switch has been turned from ON to off
- Situations in which some or all of the functions of the system cannot operate: →[P.245](toyota-safety-sense.md#page-245)

### LTA control when operation is canceled

When emergency driving stop system operation is canceled, LTA control may also be canceled.

## Warning phase 1

If driving operations are not detected after the hands off steering wheel warning operates, a buzzer will sound intermittently and a message will be displayed to warn the driver, and the system will judge if the driver is responsive or not. If driving operations, such as holding the steering wheel, are not performed within a certain amount of time, the system will enter warning phase 2.

Depending on the type of detection of the driver’s unresponsiveness, the system may skip warning phase 1 and start the control of warning phase 2.

## Warning phase 2

After entering warning phase 2, a buzzer will sound in short intervals and a message will be displayed to warn the driver, and the vehicle will slowly decelerate. If driving operations, such as holding the steering wheel, are not performed within a certain amount of time, the system will determine that the driver is not responsive and enter the deceleration stop phase.

<a id="page-296"></a>

When the vehicle is decelerating, the brake lights may illuminate, depending on the road conditions, etc.

After the vehicle has decelerated a certain amount, the emergency flashers (hazard lights) will flash.

## Deceleration stop phase

After the driver is judged as being not responsive, a buzzer will sound continuously and a message will be displayed to warn the driver, and the vehicle will slowly decelerate and stop. While the vehicle is decelerating, the emergency flashers (hazard lights) will flash to warn other drivers of the emergency.

## Stop hold phase

After the vehicle is stopped, the parking brake will be applied automatically. After entering the stop and hold phase, the buzzer will continue sounding continuously, the emergency flashers (hazard lights) will flash to warn other drivers of the emergency, and the doors will unlock.

### Restricted functions after the operation is canceled

After shifting to the deceleration stop phase, the following functions will not be available until the hybrid system is re-started even though the emergency driving stop system is canceled:

- LTA

---

| ⬅️ Previous | ⬆️ Top | Next ➡️ |
|:---|:---:|---:|
| [Cruise control](cruise-control.md) | [Top](#emergency-driving-stop-system) | [Speed limiter](speed-limiter.md) |
