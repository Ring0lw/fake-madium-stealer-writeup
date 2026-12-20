# fake madium stealer writeup

a fake madium roblox executor that drops a java stealer and rat calling itself haze

the long version is in writeup.md and on https://www.linusware.org/forum/haze

- no samples and no ida databases in here and the hashes in iocs.txt will find them
- dont run the samples outside a vm with the network off
- the java side is wrapped in hashira 2.0.0 and tools/jvm.py is a tiny jvm that runs their own decryptors without running their code
- unzip the jar somewhere and point the tools at that folder
- decryptAll.py pulls every string into a jsonl and stringReport.py makes it readable
- vaultDump.py pulls the native dlls out of their vault
- manifestDecode.py opens the c2 manifest they keep in an ethereum contract and strings/manifestEthCall.json is a saved answer to try it on
- applyNames.py puts my names and types on a fresh ida database of d0.dat d4.dat or morvay.flu
- haze.yar is nine yara rules and iocs.txt is every indicator
- the emulator only knows the jdk calls this sample needed so a newer build will probaly whine about a missing stub
- d2.dat the hvnc exe wasnt in this build

license
- writeup and screenshots are CC BY 4.0 so credit ring0 and link back
- tools and yara rules are MIT

credits
- ring0
- Claude Fable 5.2 for the VM
