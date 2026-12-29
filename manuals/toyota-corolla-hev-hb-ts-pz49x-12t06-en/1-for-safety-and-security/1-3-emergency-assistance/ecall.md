---
title: "eCall"
part: "1 For safety and security"
section: "1-3. Emergency assistance"
pages: [70, 80]
---

📚 [Index](../../INDEX.md) › [1 For safety and security](../README.md) › [1-3. Emergency assistance](../README.md#1-3-emergency-assistance) · pages 70–80

| ⬅️ Previous | Next ➡️ |
|:---|---:|
| [Child restraint systems](../1-2-child-safety/child-restraint-systems.md) | [Hybrid system features](../1-4-hybrid-system/hybrid-system-features.md) |

<a id="page-70"></a>

# eCall\*1, 2

\*1: If equipped

\*2: Operates within the eCall coverage. The system name differs depending on the country.

**eCall is a telematics service that uses Global Navigation Satellite System (GNSS) data and embedded cellular technology to enable the following emergency calls to be made: Automatic emergency calls (Automatic Collision Notification) and manual emergency calls (by pressing the “SOS” button). This service is required by European Union Regulations.**

## System components

**Type A**

![eCall system components, type A](figures/p070-1-ecall-components-type-a.webp)

**Type B**

![eCall system components, type B](figures/p070-2-ecall-components-type-b.webp)

`A` Microphone (driver’s side)

`B` “SOS” button\*

`C` Indicator lights

\*: This button is intended for communication with the eCall system operator. Other SOS buttons available in other systems of a motor vehicle do not relate to the device and are not intended for communication with the eCall system operator.

## Emergency Notification Services

### Automatic Emergency Calls

<a id="page-71"></a>

If any airbag deploys, the system is designed to automatically call the eCall control center.\* The answering operator receives the vehicle’s location, the time of the incident and the vehicle VIN, and attempts to speak with the vehicle occupants to assess the situation. If the occupants are unable to communicate, the operator automatically treats the call as an emergency and contacts the nearest emergency services provider (112 system etc.) to describe the situation and request that assistance be sent to the location.

\*: In some cases, the call cannot be made. (→[P.72](ecall.md#page-72))

### Manual Emergency Calls

In the event of an emergency, press the “SOS” button to call the eCall control center.\* The answering operator will determine your vehicle’s location, assess the situation, and dispatch the necessary assistance required.

Make sure to open the cover before pressing the “SOS” button.

![Opening the cover of the SOS button](figures/p071-1-sos-button-cover.webp)

If you accidentally press the “SOS” button, tell the operator that you are not experiencing an emergency.

\*: In some cases, the call cannot be made. (→[P.72](ecall.md#page-72))

## Indicator lights

When the power switch is turned to ON, the red indicator light will illuminate for 10 seconds. Then, the green indicator light will illuminate for 2 seconds and remain illuminated if the system is functioning properly. The indicator lights indicate the following:

- If the green indicator light illuminates and stays on, the system is enabled.
- If the green indicator light flashes, an automatic or manual Emergency Call is being made.
- If the red indicator light illuminates and a buzzer sounds 5 times (on some models) at any time other than immediately after the power switch is turned to ON, the system may be malfunctioning or the backup battery may be depleted.
- If the red indicator light blinks for approximately 30 seconds during an Emergency Call, the call has been disconnected or the cellular network signal is weak.

### Free/Open Source Software Information

This product contains Free/Open Source Software (FOSS).

The license information and/or the source code of such FOSS can be found at the following URL.

http://www.opensourceautomotive.com/dcm/19MC/

<a id="page-72"></a>

> [!CAUTION]
> **WARNING**
>
> #### When the Emergency Call may not be made
>
> - It may not be possible to make Emergency Calls in any of the following situations. In such cases, report to emergency services provider (112 system etc.) by other means such as nearby public phones.
>   - Even when the vehicle is in the cellular phone service area, it may be difficult to connect to the eCall control center if the reception is poor or the line is busy. In such cases, even though the system attempts to connect to the eCall control center, you may not be able to connect to the eCall control center to make Emergency Calls and contact emergency services.
>   - When the vehicle is out of the cellular phone service area, the Emergency Calls cannot be made.
>   - When any related equipment (such as the “SOS” button panel, indicator lights, microphone, speaker, DCM, antenna, or any wires connecting the equipment) is malfunctioning, damaged or broken, the Emergency Call cannot be made.
>   - During an Emergency Call, the system makes repeated attempts to connect to the eCall control center. However, if it cannot connect to the eCall control center due to poor radio wave reception, the system may not be able to connect to the cellular network and the call may finish without connecting. The red indicator light will blink for approximately 30 seconds to indicate this disconnection.
> - If the 12-volt battery’s voltage decreases or there is a disconnection, the system may not be able to connect to the eCall control center.
>
> #### When the Emergency Call system is replaced with a new one
>
> The Emergency Call system should be registered. Contact any authorized Toyota retailer or Toyota authorized repairer, or any reliable repairer.
>
> #### For your safety
>
> - Please drive safely.\
>   The function of this system is to assist you in making the Emergency Call in case of accidents such as traffic accidents or sudden medical emergencies, and it does not protect the driver or passengers in any way. Please drive safely and fasten your seatbelts at all times for your safety.
> - In case of an emergency, make lives the top priority.
> - If you smell anything burning or other unusual smells, leave the vehicle and evacuate to a safe area immediately.
> - If the airbags deploy when the system is operating normally, the system makes emergency call. The system also makes emergency call when the vehicle is struck from the rear or rolls over, even if the airbags do not deploy.
> - For safety, do not make the Emergency Call while driving.\
>   Making calls during driving may cause mishandling of the steering wheel, which may lead to unexpected accidents.\
>   Stop the vehicle and confirm the safety of your surroundings before making the Emergency Call.
> - When changing fuses, please use the specified fuses. Using other fuses may cause ignition or smoke in the circuit and lead to a fire.

<a id="page-73"></a>

> [!CAUTION]
> **WARNING**
>
> - Using the system while there is smoke or an unusual smell may cause a fire. Stop using the system immediately and consult any authorized Toyota retailer or Toyota authorized repairer, or any reliable repairer.

> [!WARNING]
> **NOTICE**
>
> #### To prevent damage
>
> Do not pour any liquids onto the “SOS” button panel, etc. and do not impact it.
>
> #### If the “SOS” button panel, speaker or microphone malfunctions during an Emergency Call or manual maintenance check
>
> It may not be possible to make Emergency Calls, confirm the system status, or communicate with the eCall control center operator. If any of the above equipment is damaged, please consult any authorized Toyota retailer or Toyota authorized repairer, or any reliable repairer.

<a id="page-74"></a>

## System overview of added service

### Data processing flow

![Data processing flow of the added service](figures/p074-1-data-processing-flow.webp)

`A` Server

`B` Storage

`C` Processing

`D` DCM

1. Customer activates service on Toyota Customer portal & accepts terms of services according to GDPR.
2. Server activates the service in the DCM and defines which vehicle data to collect.
3. Defined vehicle data is collected by the DCM.
4. Data is shared with the server.
5. Data is stored in the server.
6. Data is processed in the server for fulfilling the service.
7. Processed data is presented to the customer.

For a list of eligible service please visit the Toyota Customer portal.

<a id="page-75"></a>

## Implementing Regulation

<table>
<tr><td colspan="3">Implementing Regulation Annex1 PART3 User Information</td><td>Conformity</td></tr>
<tr><td colspan="4">1. DESCRIPTION OF THE ECALL IN-VEHICLE SYSTEM</td></tr>
<tr><td rowspan="5"></td><td>1.1.</td><td>Overview of the 112-based eCall in-vehicle system, its operation and functionalities</td><td>O</td></tr>
<tr><td>1.2.</td><td>The 112-based eCall service is a public service of general interest and is accessible free of charge.</td><td>O</td></tr>
<tr><td>1.3.</td><td>The 112-based eCall in-vehicle system is activated by default. It is activated automatically by means of in-vehicle sensors in the event of a severe accident. It will also be triggered automatically when the vehicle is equipped with a TPS system which does not function in the event of a severe accident.</td><td>O</td></tr>
<tr><td>1.4.</td><td>The 112-based eCall in-vehicle system can also be triggered manually, if needed. Instructions for manual activation of the system</td><td>O</td></tr>
<tr><td>1.5.</td><td>In the event of a critical system failure that would disable the 112-based eCall in-vehicle system, the following warning will be given to the occupants of the vehicle</td><td>O</td></tr>
</table>

<a id="page-76"></a>

<table>
<tr><td colspan="3">Implementing Regulation Annex1 PART3 User Information</td><td>Conformity</td></tr>
<tr><td colspan="4">2. INFORMATION ON DATA PROCESSING</td></tr>
<tr><td rowspan="5"></td><td>2.1.</td><td>Any processing of personal data through the 112-based eCall in-vehicle system shall comply with the personal data protection rules provided for in Directives 95/46/EC and 2002/58/EC, and in particular, shall be based on the necessity to protect the vital interests of the individuals in accordance with Article 7(d) of Directive 95/46/EC.</td><td>O</td></tr>
<tr><td>2.2.</td><td>Processing of such data is strictly limited to the purpose of handling the emergency eCall to the single European emergency number 112.</td><td>O</td></tr>
<tr><td colspan="3">2.3. Types of data and its recipients</td></tr>
<tr><td>2.3.1.</td><td>The 112-based eCall in-vehicle system may collect and process only the following data: Vehicle Identification Number, Vehicle type (passenger vehicle or light commercial vehicle), Vehicle propulsion storage type (gasoline/diesel/CNG/LPG/electric/hydrogen), Vehicle last three locations and direction of travel, Log file of the automatic activation of the system and its timestamp</td><td>O</td></tr>
<tr><td>2.3.2.</td><td>Recipients of data processed by the 112-based eCall in-vehicle system are the relevant public safety answering points designated by the respective public authorities of the country on which territory they are located, to first receive and handle eCalls to the single European emergency number 112.</td><td>O</td></tr>
</table>

<a id="page-77"></a>

<table>
<tr><td colspan="3">Implementing Regulation Annex1 PART3 User Information</td><td>Conformity</td></tr>
<tr><td rowspan="6"></td><td colspan="3">2.4. Arrangements for data processing</td></tr>
<tr><td>2.4.1.</td><td>The 112-based eCall in-vehicle system is designed in such a way as to ensure that the data contained in the system memory is not available outside the system before an eCall is triggered.</td><td>O</td></tr>
<tr><td>2.4.2.</td><td>The 112-based eCall in-vehicle system is designed in such a way as to ensure that it is not traceable and not subject to any constant tracking in its normal operation status.</td><td>O</td></tr>
<tr><td>2.4.3.</td><td>The 112-based eCall in-vehicle system is designed in such a way as to ensure that data in the system internal memory is automatically and continuously removed.</td><td>O</td></tr>
<tr><td>2.4.3.1.</td><td>The vehicle location data is constantly overwritten in the internal memory of the system so as always to keep maximum of the last three up-to-date locations of the vehicle necessary for the normal functioning of the system.</td><td>O</td></tr>
<tr><td>2.4.3.2.</td><td>The log of activity data in the 112-based eCall in-vehicle system is kept for no longer than necessary for attaining the purpose of handling the emergency eCall and in any case not beyond 13 hours from the moment an emergency eCall was initiated.</td><td>O</td></tr>
</table>

<a id="page-78"></a>

<table>
<tr><td colspan="3">Implementing Regulation Annex1 PART3 User Information</td><td>Conformity</td></tr>
<tr><td rowspan="4"></td><td colspan="3">2.5. Modalities for exercising data subject’s rights</td></tr>
<tr><td>2.5.1.</td><td>The data subject (the vehicle’s owner) has a right of access to data and as appropriate to request the rectification, erasure or blocking of data, concerning him or her, the processing of which does not comply with the provisions of Directive 95/46/EC. Any third parties to whom the data have been disclosed have to be notified of such rectification, erasure or blocking carried out in compliance with this Directive, unless it proves impossible or involves a disproportionate effort.</td><td>O</td></tr>
<tr><td>2.5.2.</td><td>The data subject has a right to complain to the competent data protection authority if he or she considers that his or her rights have been infringed as a result of the processing of his or her personal data.</td><td>O</td></tr>
<tr><td>2.5.3.</td><td>Contact service responsible for handling access requests (if any):<br>→<a href="ecall.md#page-80">P.80</a></td><td>O</td></tr>
</table>

<a id="page-79"></a>

<table>
<tr><td colspan="3">Implementing Regulation Annex1 PART3 User Information</td><td>Conformity</td></tr>
<tr><td colspan="4">3. INFORMATION ON THIRD PARTY SERVICES AND OTHER ADDED VALUE SERVICES (IF FITTED)</td></tr>
<tr><td rowspan="7"></td><td>3.1.</td><td>Description of the operation and the functionalities of the TPS system/added value service</td><td>→<a href="ecall.md#page-74">P.74</a></td></tr>
<tr><td>3.2.</td><td>Any processing of personal data through the TPS system/other added value service shall comply with the personal data protection rules provided for in Directives 95/46/EC and 2002/58/EC.</td><td>O</td></tr>
<tr><td>3.2.1.</td><td>Legal basis for the use of TPS system and/or added value services and for processing data through them</td><td>The European Union General Data Protection Regulation</td></tr>
<tr><td>3.3.</td><td>The TPS system and/or other added value services shall process personal data only on the base of the explicit consent of the data subject (the vehicle’s owner or owners).</td><td>O</td></tr>
<tr><td>3.4.</td><td>Modalities for data processing through TPS system and/or other added value services, including any necessary additional information regarding traceability, tracking and processing of personal data</td><td>→<a href="ecall.md#page-74">P.74</a></td></tr>
<tr><td>3.5.</td><td>The owner of a vehicle equipped with a TPS eCall system and/or other added value service in addition to the 112-based eCall in-vehicle system has the right to choose to use the 112-based eCall in-vehicle system rather than the TPS eCall system and the other added value service.</td><td>O</td></tr>
<tr><td>3.5.1.</td><td>Contact details for handling TPS eCall system deactivation requests</td><td>N/A</td></tr>
</table>

<a id="page-80"></a>

### Service responsible for handling access requests

| Country | Contact information |
|---|---|
| Austria | datenschutz@toyota-frey.at |
| Belgium/Luxembourg | privacy@toyota.be |
| Croatia | dpcp@toyota.hr |
| Czech Republic/Hungary/Slovakia | adatvedelem@toyota-ce.com |
| Denmark | toyota@toyota.dk og |
| Estonia | privacy@toyota.ee |
| Finland | tietosuoja@toyota.fi |
| France | delegue.protectiondonnees@toyota-europe.com |
| Germany | Toyota.Datenschutz@toyota.de |
| Great Britain | privacy@tgb.toyota.co.uk |
| Greece | customer@toyota.gr |
| Iceland | personuvernd@toyota.is |
| Ireland | customerservice@toyota.ie |
| Italy | tmi.dpo@toyota-europe.com |
| Netherlands | www.toyota.nl/klantenservice |
| Norway | personvern@toyota.no |
| Poland | klient@toyota.pl |
| Portugal | gestaodadospessoais@toyotacaetano.pt |
| Romania | relatii.clienti@toyota.ro |
| Slovenia | dpcp@toyota.si |
| Spain | clientes@toyota.es / dpo@toyota.es. |
| Sweden | integritet@toyota.se |
| Switzerland | info@toyota.ch |

---

| ⬅️ Previous | ⬆️ Top | Next ➡️ |
|:---|:---:|---:|
| [Child restraint systems](../1-2-child-safety/child-restraint-systems.md) | [Top](#ecall1-2) | [Hybrid system features](../1-4-hybrid-system/hybrid-system-features.md) |
