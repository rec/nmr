# nmr

The page starts in **Clock** when the URL has no mode. Click the underlined title
to cycle through **Clock**, **Count**, and **Name**. The page keeps its layout as you change
modes. Long values scroll inside their regions.

## Name

Edit the true name to display its object. In the name editor,
Space accepts the suggested word, Left/Right move through completions, and Up/Down
choose suggestions. Paste a complete name to load it.
Use the CLI's encode operation to turn a date, coordinate or melody into a
truename. The browser opens the resulting words in Name mode.

## Type

Use the menu at the top left to choose **All types** or a specific Type.
A selected Type supplies the prefix, so the truename field shows just the
words. Changing Type in Count preserves its number. In Name, the same words
can identify a different object. For a pasted name, select All types or the
matching type. Finite types wrap.

## Count and Clock

Count shows the current integer index's truename below the number. It plays,
waits two seconds, then advances by one unless the link specifies an increment.
It keeps counting while muted. Clock generates its index from the current UTC
date and time and decodes it within the selected Type, or globally.
Clock plays the first tune immediately, lets it finish, waits the shared delay,
then plays the tune for the next new whole second. The display keeps updating
each second. Use Display UTC in Sound to show the timestamp in UTC.
Entering Clock selects All types. The current index's truename appears above
the date and time. Click the truename to open its page. You can
select a specific Type afterward.
All types follows the catalogue's numeric ordering. Some types occur more
often, and music selects only some readings because each phrase finishes first.

## Playback

The speaker button toggles mute and starts muted. The music keeps progressing
and the score highlights notes while muted. In Count and Name, the music area
also shows the tune's name and playback status.
A wrapped object's canonical name can differ from the name used for music.
With Chord selected, the object panel shows the chord. The lower score always
shows the melody that plays. Press a chord to hear it over the current tune.
It sounds for at least one beat and sustains while held.
The notes stay highlighted while the displayed chord is sounding.
Changing mode or Type lets the current tune finish.
Clicking the tune score again fades out the current playback over 30 ms as it
restarts. Unmuting during a silent preview enables sound for the next tune.
The last score remains visible after playback ends.

Open **Sound** with the note icon to adjust volume, root, time signature,
or highlight color. Volume starts at −3 dB.
The play/pause icon to the left of mute freezes Clock, Count, and their audio.
It starts running. Resume catches Clock up to the current time and continues
Count from its paused number. It is hidden in Name mode. Mute stays independent.
The sound shifts the mix of odd and even harmonics over a
12-second cycle, even during held notes. The fundamental and overall harmonic
energy stay steady instead of fading the bright part of the sound in and out.
Slower changes move the stereo position and a quiet short echo across tunes.
Note timings and volume envelopes stay the
same. The echo adds a short tail.
## Sharing

To share a fixed value from Clock, click the truename and copy the page address.
In Count, copy **Object name** when it appears or the truename below the count.
Include the type as a prefix if you selected a specific Type. Truenames are
reversible, including names for private phone numbers or locations. Copy the address bar to share a
view. Opening or reloading that link sends its query
to the host. Conversion runs locally after the browser downloads its runtime.
The installed CLI can decode offline.
