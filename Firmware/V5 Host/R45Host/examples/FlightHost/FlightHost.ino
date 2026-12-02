// FlightHost -- the R45 sensor's host program on the Quest MicroLab (flight and bench: it is the same program).
//   * MicroLab (Quest's MicroLabLibrary 1.0.0) is driven by src/quest_iface.cpp when <MicroLab.h> is installed: begin(), setCameraLED("off") once, doBackgroundTasks()
//     every loop, write(topic, data) per dashboard line, getAbsoluteTime() for the host clock. This sketch must NOT call MicroLab.begin() or any camera function
//     itself, and must not call MicroLab.beginDebugSerial() (GPIO0/1) or open Serial2 (GPIO20/21, Quest's coprocessor link).
//   * order (v4.9): GPIO13 LOW first (HOST_RST: the sensor must run while Quest's begin() blocks ~1 s), then MicroLab.begin(), then setCameraLED("off") once. host.begin()
//     does all of it; the explicit call below only documents it.
//   * tables: tools/bin2header.py turns the CRC-sealed table image from the ground (2116 bytes, layout 6) into r45_table.h; the host uploads it after every sensor boot
//     whose table CRC differs, and refuses it before sending anything if size, CRC-32 or any range is wrong.
//   * firmware image (container v2, fw >= 4.6): tools/image_tool.py seal (TBYB update image) -> tools/bin2header.py ... R45_IMAGE -> r45_image.h, plus R45_ARM_IMAGE_SLOT (the INACTIVE slot, 0 or 1)
//     arms ONE update session; leave it out for normal flights. IMG OK appears ~75 s after the reboot (the new image buys itself at 60 s). See OPS-NOTE.md section 3.
#include <R45Host.h>

#if __has_include("r45_table.h")
#include "r45_table.h"            // const uint8_t R45_TABLE[2116]
#define HAVE_TABLE 1
#endif
#if __has_include("r45_image.h") && defined(R45_ARM_IMAGE_SLOT)
#include "r45_image.h"            // const uint8_t R45_IMAGE[]
#define HAVE_IMAGE 1
#endif

R45Host host;

void setup()
{
    R45Host::questStart();        // GPIO13 LOW, MicroLab.begin() (~1 s), setCameraLED("off") (up to 2 s): in this order, before anything else slow
    host.begin();                 // (begin() would do the same by itself)
#ifdef HAVE_TABLE
    host.tableRegister(R45_TABLE, sizeof R45_TABLE);
#endif
#ifdef HAVE_IMAGE
    host.imageArm(R45_IMAGE, sizeof R45_IMAGE, R45_ARM_IMAGE_SLOT);
#endif
}

void loop()
{
    quest_background_tasks();     // MicroLab.doBackgroundTasks(): first, every loop
    host.poll();
}
