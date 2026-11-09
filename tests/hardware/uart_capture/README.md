# F401 UART DMA physical gate — pending

No board or physical COM capture was exercised in this run. Native register tests
and firmware links establish software evidence only.

1. Record NUCLEO-F401RE revision, pin/bridge routing, receiver/probe model, exact
   firmware ELF/BIN/map/build ID, source/config/toolchain/dependency hashes and
   actual APB1/timestamp frequencies. Check PA2/USART2 TX routing, common ground,
   compatible3.3V levels, exclusive DMA1 stream6/channel4 and UART ownership.
2. Flash through the application's normal reviewed procedure. Save binary-safe
   921600-baud8N1 bytes using `rtostwin capture --port <port> --output <new-dir>`.
   Preserve raw.bin, metadata and errors. Decode the common v2 stream and compare
   independent generated-event counts, device counters and reconstructed events.
3. Observe DMA EN/TC, UART TC and ownership with a logic trace/debugger marker.
   Exercise repeated frames, receiver stalls/disconnect/reconnect, cancellation
   while DMA runs, partial errors and repeated stop/init. Accepted bytes must stay
   unchanged until confirmed reader quiescence; a stuck EN must not release them.
4. Retain bad/truncated raw prefixes and prove later SESSION/build/map recovery.
   Record physical timing/CPU/stack/masked intervals separately from compile sizes.
   No receiver ACK exists; UART TC alone is not delivery evidence.

Publish evidence only after explicit authorization. Until these steps execute,
this physical gate remains open.
