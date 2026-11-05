"""prproj extraction on a hand-built miniature project (no client data)."""
import gzip

from editor_agent.prproj import extract, load_xml, profile

T = 254016000000


def _project() -> bytes:
    clips = [(2, 5, 0, 3), (5, 8, 3, 6), (12, 15, 6, 9)]  # src in, src out, timeline start, end
    parts = [
        '<PremiereData Version="3">',
        '<Media ObjectUID="m1"><VideoStream ObjectRef="10"/><Title>raw.mov</Title></Media>',
        (f'<VideoStream ObjectID="10"><Duration>{20 * T}</Duration><FrameRate>{T // 25}</FrameRate>'
        '<FrameRect>0,0,1920,1080</FrameRect></VideoStream>'),
        '<AudioMediaSource ObjectID="20"><MediaSource><Media ObjectURef="m1"/></MediaSource></AudioMediaSource>',
    ]
    refs = []
    for k, (a, b, s, e) in enumerate(clips):
        parts += [
            (f'<AudioClip ObjectID="3{k}"><Clip><Source ObjectRef="20"/><InPoint>{a * T}</InPoint>'
            f'<OutPoint>{b * T}</OutPoint></Clip></AudioClip>'),
            f'<SubClip ObjectID="4{k}"><Clip ObjectRef="3{k}"/><Name>c{k}</Name></SubClip>',
            (f'<AudioClipTrackItem ObjectID="5{k}"><ClipTrackItem><TrackItem><Start>{s * T}</Start>'
            f'<End>{e * T}</End></TrackItem><SubClip ObjectRef="4{k}"/></ClipTrackItem></AudioClipTrackItem>'),
        ]
        refs.append(f'<TrackItem Index="{k}" ObjectRef="5{k}"/>')
    parts += [
        (f'<AudioClipTrack ObjectUID="t1"><ClipTrack><ClipItems><TrackItems>{"".join(refs)}'
        '</TrackItems></ClipItems></ClipTrack></AudioClipTrack>'),
        ('<AudioTrackGroup ObjectID="60"><TrackGroup><Tracks><Track Index="0" ObjectURef="t1"/></Tracks>'
        '</TrackGroup></AudioTrackGroup>'),
        ('<Sequence ObjectUID="s1"><Name>FINAL</Name><TrackGroups><TrackGroup><Second ObjectRef="60"/>'
        '</TrackGroup></TrackGroups></Sequence>'),
        '</PremiereData>',
    ]
    return gzip.compress("".join(parts).encode())


def test_profile_recovers_editor_trims(tmp_path):
    f = tmp_path / "mini.prproj"
    f.write_bytes(_project())
    prof = profile(extract(load_xml(str(f))))
    assert prof["sequence"] == "FINAL" and prof["main_source"] == "raw.mov"
    assert prof["removed"] == [[0.0, 2.0], [8.0, 12.0], [15.0, 20.0]]
    assert prof["cuts_without_removal"] == 1
    assert prof["output_s"] == 9.0 and prof["chronological"]
    assert prof["recall_ceiling"]["word_level"]["gaps_reachable"] == 3
