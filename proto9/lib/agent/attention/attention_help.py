# attention_help: the help rows of the attention calls ("X attention help").
# One list, read by Attention.call and by the agent's help (through attention_plug.HELP).
HELP = [('ask --from <root> [--kind K] [--level L] [--by T] [--topic W] [-t S]', 'ask the user one thing (the item, JSON, on stdin); 3 = taken'),
        ('notify --from <root> [--level L] [--by T] [--topic W] [--replace KEY]', 'tell the user one thing, no answer wanted'),
        ('check ask|notify ...', 'the same words and stdin, judged only: nothing queued or counted'),
        ('record ask|notify ...', 'shown to the user on screen already: counted, not queued'),
        ('listen [-t S] <id>', 'wait for the answer to an ask'),
        ('rm <id>', 'withdraw an item you sent'),
        ('get [-j] <id>', 'one item'),
        ('ls [--from <root>] [--state S] [-j]', 'the items waiting (or of one state, or all); looking changes nothing'),
        ('status [--from <root>]', 'afk or back, how many wait, how long an answer usually takes'),
        ('limit ls|status [--from <root>]', 'the limit table; how much of each limit is used'),
        ('readings', 'one JSON line: the readings so far'),
        ('next --via <way> [--more] [-j]', "the user's side: take the next batch (marks it shown)"),
        ('answer [--once] <id> <words> | --recommended <id>... | --all', "the user's side: answer, --once: refuse an ask already answered"),
        ('drop <id> [reason]', "the user's side: do not ask me this"),
        ('later <id> [--until T]', "the user's side: put it back in the queue"),
        ('forward mail|talk', 'what the two hooks call, their event on stdin'),
        ('sweep', 'do now what time brings (expired items, the butler\'s waits)')]
