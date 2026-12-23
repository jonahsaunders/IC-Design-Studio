"""Eight original VGA games with cumulative, evidence-graded Student Hub lessons."""
from . import student_arcade_benches
from .model import example, validate

DOC = 'STUDENT_VGA_ARCADE.md'
STARTER_PREFIX = 'arcade-'
DESIGN_PREFIX = 'arcade_'

# Each edit lists the intended line, the starter fault, and the reasoning task.
GAMES = {
    'switchyard_signals': ('Switchyard Signals', 12, (
        ('map', 'Draw a track tile map',
         'Render both track lanes and their destination stations.',
         'if((ty==3 || ty==8) && tx>0 && tx<15) tile=1;',
         'if((ty==4 || ty==8) && tx>0 && tx<15) tile=1;',
         'Read the row comparisons and align the upper rail with the upper station.'),
        ('motion', 'Move trains along their tracks',
         'Advance the trains one tile per permitted game tick.',
         "else if(red_x!=6 || red_go) red_x<=red_x+1'b1;",
         "else if(red_x!=6 || red_go) red_x<=red_x+2'd2;",
         'Use the frame-derived game tick as an enable and compare both position counters.'),
        ('switch', 'Latch a route at the switch',
         'Keep the selected exit stable from junction admission through exit.',
         'if(red_go) red_upper<=requested_upper;',
         'if(red_go) red_upper<=!requested_upper;',
         'Capture the actual requested route at admission. Toggle the switch on the next tick and follow the train.'),
        ('interlock', 'Reserve the track and score deliveries',
         'Admit only one train to the bridge and award correct deliveries once.',
         'wire blue_go=blue_x==6 && !occupied && !red_go;',
         'wire blue_go=blue_x==6 && !occupied;',
         'Block simultaneous blue admission when red has the grant. Trace both grants into their approach positions.'),
    )),
    'mirror_relay': ('Mirror Relay', 8, (
        ('board', 'Draw mirrors, emitters and receivers',
         'Show the source and splitter at their declared coordinates.',
         'if(tx==1 && ty==6) tile=2;',
         'if(tx==1 && ty==6) tile=0;',
         'Give the emitter its cyan palette index and inspect its position relative to the first mirror.'),
        ('pulse', 'Trace a pulse through a mirror',
         'Move a pulse along the grid and turn east to north on a slash mirror.',
         "reflect=slash ? (2'd3-dir) : (2'd1-dir);",
         "reflect=slash ? (2'd1-dir) : (2'd3-dir);",
         'Use the east, south, west, north encoding to write the two orientation reflections.'),
        ('split', 'Add a splitter and two receivers',
         'Fork the pulse and receive both arrivals within the scoring window.',
         'seen_splitter<=1; split<=1; split_y<=3;',
         'seen_splitter<=1; split<=0; split_y<=3;',
         'Start the short branch once when the main pulse reaches the splitter.'),
        ('loops', 'Stop loops and count arrivals once',
         'Terminate a revisited directed tile state and prevent duplicate receiver credit.',
         'if(outside || visited[state_addr] || age==47 || main_arrival) beam<=0;',
         'if(outside || age==47 || main_arrival) beam<=0;',
         'Include direction in the visited address. Keep the age ceiling and receiver mask as separate limits.'),
    )),
    'tide_gates': ('Tide Gates', 7, (
        ('water', 'Store and draw water on a tile grid',
         'Initialize seven parcels at each inlet and draw the filled source tile.',
         "north<=48'd56; south<=48'd56; top_open<=1; tide<=0;",
         "north<=48'd48; south<=48'd56; top_open<=1; tide<=0;",
         'Place the northern value in the second three-bit cell as well as the southern value.'),
        ('flow', 'Update water one tick at a time',
         'Move one parcel out of the source and conserve fourteen parcels across both channels.',
         "next_north[column*3+:3]=next_north[column*3+:3]-1'b1;",
         "next_north[column*3+:3]=next_north[column*3+:3];",
         'Debit the source and credit the destination in the same proposed update.'),
        ('gate', 'Drive sluices and honor reservoir capacity',
         'Route water through the selected gate and never add an eighth parcel to a cell.',
         '(column!=7 || north_gate)) begin',
         "(column!=7 || 1'b1)) begin",
         'Use the gate selection on the northern transfer. The southern gate uses the inverse selection.'),
        ('level', 'Complete a level before high tide',
         'Fill both reservoirs to five parcels without overflow or a premature win.',
         'assign won=north[44:42]>=5 && south[44:42]>=5;',
         'assign won=north[44:42]>=5 || south[44:42]>=5;',
         'Require both reservoirs to meet their goal. Freeze completed state and keep the parcel total unchanged.'),
    )),
    'orbital_salvage': ('Orbital Salvage', 5, (
        ('fixed', 'Add fixed-point flight controls',
         'Accelerate by one sub-tile unit and update fractional position on each game tick.',
         'if(plus&&!minus&&velocity<4) accelerate=velocity+1;',
         'if(plus&&!minus&&velocity<4) accelerate=velocity+2;',
         'Increment the signed velocity by one and compare the accumulated fixed-point position.'),
        ('sprites', 'Draw the tug, cargo and base',
         'Align the sprites with the coarse tile coordinates derived from fractional state.',
         'if(tx==xpos[6:3] && ty==ypos[6:3]) tile=attached ? 5 : 2;',
         'if(tx==xpos[3:0] && ty==ypos[3:0]) tile=attached ? 5 : 2;',
         'Use the high bits of position for drawing. Leave the low bits available for motion.'),
        ('matching', 'Match distance and closing speed',
         'Reject a fast pass through the cargo and accept a slow aligned contact.',
         'dvx>=-1 && dvx<=1 && vy>=-1 && vy<=1;',
         'vy>=-1 && vy<=1;',
         'Bound relative horizontal speed as well as vertical speed and distance.'),
        ('tow', 'Tow cargo home and score once',
         'Finish a delivery once while spawning a fresh cargo target away from the base.',
         "score<=score+1'b1; attached<=0;",
         "score<=score; attached<=0;",
         'Increment score when the attached tug reaches the base and clear attachment on that tick.'),
    )),
    'lantern_rescue': ('Lantern Rescue', 7, (
        ('dark', 'Draw a dark map with a clear hatch',
         'Distinguish a wall tile and the starting rover from the unlit floor.',
         'if(wall(tx,ty)) tile=1;',
         'if(wall(tx,ty)) tile=15;',
         'Use a visible wall color and keep hatch and rover priority above the floor.'),
        ('beam', 'Render a directional lantern beam',
         'Show the forward cone and keep behind and wall-blocked tiles dark.',
         'visible=enabled&&depth>=1&&depth<=4&&square<=depth;',
         'visible=enabled&&depth>=1&&depth<=2&&square<=depth;',
         'Keep depth limited to four forward tiles and evaluate the side-distance mask.'),
        ('reveal', 'Reveal robots inside the beam',
         'Remember the discovered robot and display it in the map.',
         'revealed<=revealed | {visible(13,9,x,y,facing,lit),visible(11,4,x,y,facing,lit),visible(4,2,x,y,facing,lit)};',
         'revealed<=revealed;',
         'Accumulate discovery bits, so each illuminated robot stays discoverable after the beam turns away.'),
        ('rescue', 'Budget battery and evacuate robots',
         'Drain the lamp off the hatch, recharge on return, and prevent double credit.',
         "rescued<=rescued|carrying; carrying<=0; score<=score+1'b1;",
         "rescued<=rescued; carrying<=0; score<=score+1'b1;",
         'Set the rescued bit for the carried robot before the next pickup can occur.'),
    )),
    'color_foundry': ('Color Foundry', 10, (
        ('belt', 'Render a moving conveyor',
         'Draw the part in its chronological slot on the conveyor row.',
         'if(ty==5) tile=part(shown);',
         'if(ty==7) tile=part(shown);',
         'Give each slot two screen columns on the correct belt row.'),
        ('seed', 'Spawn parts with repeatable sequences',
         'Advance the nonzero LFSR and reproduce its first five states after restart.',
         'seed<={seed[2:0],seed[3]^seed[2]};',
         'seed<=seed;',
         'Advance the feedback register only when a part is spawned.'),
        ('mix', 'Combine parts and select an order bin',
         'Merge two parts once while preserving both pigment bits.',
         'next_belt[9:8]=belt[5:4]|belt[7:6];',
         'next_belt[9:8]=belt[5:4]^belt[7:6];',
         'Use the union of the two color masks and empty the consumed belt slot.'),
        ('jam', 'Handle jams and account for every part',
         'Stop when the order bin mismatches, then release the belt and account for its contents.',
         'if(!jam) begin',
         "if(1'b1) begin",
         'Let the jam gate block shifting, shipping, and spawning together.'),
    )),
    'twin_lift': ('Twin Lift', 10, (
        ('input', 'Synchronize both lift controllers',
         'Sample both channels in the pixel clock and map player B independently.',
         'right_next=move(right_y,buttons[6],buttons[7]);',
         'right_next=move(right_y,buttons[2],buttons[3]);',
         'Route the synchronized bits 6 and 7 to lift B, keeping A on 2 and 3.'),
        ('tracks', 'Move lifts independently on their tracks',
         'Accept simultaneous movement and enforce both ends of travel.',
         "if(down&&!up&&current<9) move=current+1'b1;",
         "if(down&&!up&&current<=9) move=current+1'b1;",
         'Only increment while the car is below the last valid floor index.'),
        ('handoff', 'Transfer cargo at the shared bridge',
         'Move one cargo token to lift B when both cars reach the transfer floor.',
         'if(owner==1&&on_bridge&&action) owner<=2;',
         'if(owner==1&&on_bridge&&action) owner<=1;',
         'Replace ownership on the action edge once both next positions align.'),
        ('deliver', 'Verify deliveries during simultaneous input',
         'Score the delivered cargo once, then load a new cargo only at the left dock.',
         "else if(owner==2&&right_next==2) begin owner<=0; score<=score+1'b1; end",
         "else if(owner==2&&right_next==2) begin owner<=2; score<=score+1'b1; end",
         'Clear ownership immediately on delivery to avoid scoring a held dock position repeatedly.'),
    )),
    'echo_garden': ('Echo Garden', 7, (
        ('cues', 'Generate frame-synchronized cues',
         'Light the current directional pad and advance to the next cue after twelve ticks.',
         'tile=cue_active&&tx==pad_column(cue(cue_index)) ? 5 : 1;',
         'tile=!cue_active&&tx==pad_column(cue(cue_index)) ? 5 : 1;',
         'Show the highlighted pad during the active cue interval.'),
        ('edges', 'Capture button timing once per press',
         'Accept a matching button edge and ignore an input held across later ticks.',
         'wire [3:0] keys=buttons[3:0]&~previous[3:0];',
         'wire [3:0] keys=buttons[3:0];',
         'Compare current and saved button levels to detect rising edges.'),
        ('windows', 'Grade early, on-time and late inputs',
         'Accept both timing window boundaries and classify adjacent early and late presses.',
         'wire in_window=age>=target-2&&age<=target+2;',
         'wire in_window=age>target-2&&age<target+2;',
         'Make the acceptable window inclusive on both sides of the target.'),
        ('replay', 'Replay a pattern with optional audio',
         'Reset the round and its score while keeping the visual mode silent unless audio is enabled.',
         'state<=LISTEN; cue_index<=0; answer_index<=0; age<=0; score<=0; judgement<=0;',
         'state<=LISTEN; cue_index<=0; answer_index<=0; age<=0; score<=score; judgement<=0;',
         'Reset both sequence pointers and score on replay. Audio is controlled independently by bit 6.'),
    )),
}


def checkpoints(game):
    return tuple(item[0] for item in GAMES[game][2])


def config(game, *, completed=0):
    from .getting_started import resource_root

    _, divider, milestones = GAMES[game]
    if type(completed) is not int or not 0 <= completed <= len(milestones):
        raise ValueError('Choose how many arcade lesson repairs to apply.')
    root = resource_root()/'examples'/'student-hub'/'vga-arcade'
    filename = game+'.v'
    game_source = (root/filename).read_text(encoding='utf-8')
    for _, _, _, solved, starter, _ in milestones[completed:]:
        if game_source.count(solved) != 1:
            raise ValueError(f'Arcade fixture {filename} needs one exact edit target.')
        game_source = game_source.replace(solved, starter, 1)
    video = (root/'arcade_video.v').read_text(encoding='utf-8').replace(
        'parameter FRAME_DIVIDER=5', f'parameter FRAME_DIVIDER={divider}', 1)
    return dict(version=1, top='arcade_video', testbench='arcade_tb', include_dirs=['.'], defines={},
                waveform='wave.vcd', timeout=30, files=[
                    dict(path='arcade_video.v', role='rtl', text=video),
                    dict(path=filename, role='rtl', text=game_source),
                    dict(path='arcade_tb.sv', role='testbench',
                         text=student_arcade_benches.source(game, checkpoints(game))),
                ])


def project(game, *, completed=0):
    p = example('empty')
    p['name'] = 'VGA Arcade · '+GAMES[game][0]
    p['cells'][0].update(name='arcade_video', digital=config(game, completed=completed))
    return validate(p)


def route_id(game):
    return 'arcade-'+game.replace('_','-')


def lessons():
    result = []
    for game, (title, _, milestones) in GAMES.items():
        route = route_id(game)
        prerequisites = ['vga-beacon-finish']
        for key, name, goal, solution, _, method in milestones:
            ident = route+'-'+key
            result.append(dict(
                id=ident, title=name, topic=title+' · VGA Arcade', path='digital',
                starter=STARTER_PREFIX+game, workspace=route, arcade_game=game, extension_route=route,
                requires=prerequisites, minutes=20, skills=['VGA Playground', 'Verilog', 'Game state'],
                doc='docs/'+DOC, summary=goal,
                steps=[
                    dict(id='measure', kind='check', title='Verify the game behavior',
                         instructions=goal, rule=dict(type='digital', design=DESIGN_PREFIX+game, checkpoint=key)),
                    dict(id='explain', kind='reflection', title='Record a playtest observation',
                         instructions='Describe the input, expected game state or pixel color, and the observed result.'),
                ],
                sequence_material=dict(goal=goal, actions=[
                    f'Open {game}.v and find the logic described in this milestone.',
                    method,
                    'Apply sources, run the short reference bench, and inspect the game in VGA Playground.',
                ], solution=method, code=solution,
                    followup='Change one input sequence. Predict the game result and retain a waveform or preview observation.'),
            ))
            prerequisites = [ident]
    return result


def difficulty():
    levels = ('Easy', 'Medium', 'Medium', 'Hard')
    return {route_id(game)+'-'+stage[0]: level for game, (_, _, stages) in GAMES.items()
            for stage, level in zip(stages, levels, strict=True)}
