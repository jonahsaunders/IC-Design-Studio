* IC Design Studio 6T SRAM teaching fixture
* Ideal switch levels, zero body effect, normalized MOS strengths.
* The guide reports current-balance margins; this deck shows the six devices.
.model NCORE NMOS (LEVEL=1 VTO=0.25 KP=100u GAMMA=0)
.model PCORE PMOS (LEVEL=1 VTO=-0.25 KP=100u GAMMA=0)
.subckt CELL6 Q QB BL BLB WL VDD VSS
MP0 Q QB VDD VDD PCORE W=0.8u L=1u
MN0 Q QB VSS VSS NCORE W=2u L=1u
MP1 QB Q VDD VDD PCORE W=0.8u L=1u
MN1 QB Q VSS VSS NCORE W=2u L=1u
MA0 BL WL Q VSS NCORE W=1.2u L=1u
MA1 BLB WL QB VSS NCORE W=1.2u L=1u
.ends
VDD VDD 0 0.9
VBL BL 0 0.9
VBLB BLB 0 0.9
VWL WL 0 0
XCELL Q QB BL BLB WL VDD 0 CELL6
.nodeset V(Q)=0 V(QB)=0.9
.op
.end
