// usage: java -cp jsoup.jar:. Main PAGE [WARM_UP_PAGE]     (what it prints: ../../main.blood)
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.function.Supplier;
import org.jsoup.Jsoup;
import org.jsoup.nodes.Document;
import org.jsoup.nodes.Element;

public class Main {
    record Answer(long count, List<String> texts) {}
    record Timed<T>(T answer, List<Long> times) {}

    static final Map<String, Function<Document, Answer>> STEPS = new LinkedHashMap<>();
    static Object kept;

    static Answer count(Document d, String css) { return new Answer(d.select(css).size(), List.of()); }

    static Answer links(Document d) {
        var texts = new ArrayList<String>();
        for (Element a : d.select("a[href]")) {
            texts.add(a.attr("href"));
            texts.add(a.wholeText());
        }
        return new Answer(0, texts);
    }

    /** Runs `job` until it has taken half a second, or 25 times. */
    static <T> Timed<T> repeat(Supplier<T> job) {
        var times = new ArrayList<Long>();
        T answer = null;
        for (long spent = 0; times.isEmpty() || spent < 500_000_000L && times.size() < 25;) {
            answer = null;
            long start = System.nanoTime();
            answer = job.get();
            long took = System.nanoTime() - start;
            times.add(took);
            spent += took;
        }
        return new Timed<>(answer, times);
    }

    static void show(String name, long answer, List<Long> times) {
        var out = new StringBuilder(name + " " + answer);
        for (long t : times) out.append(" ").append(t);
        System.out.println(out);
    }

    static Document parse(String page) {
        Document d = Jsoup.parse(page);
        d.outputSettings().prettyPrint(false);
        return d;
    }

    public static void main(String[] args) throws Exception {
        STEPS.put("find_all", d -> count(d, "a"));
        STEPS.put("select", d -> count(d, "div p > a[href]:not(.external)"));
        STEPS.put("select_hard", d -> count(d, "section:has(> h2[id]) p:nth-of-type(2n+1):not(.note, :empty)"));
        STEPS.put("links", Main::links);
        STEPS.put("text", d -> new Answer(0, List.of(d.wholeText())));
        STEPS.put("print", d -> new Answer(0, List.of(d.outerHtml())));

        String page = Files.readString(Path.of(args[0]));
        if (args.length == 1) {
            kept = parse(page);
            return;
        }
        String small = Files.readString(Path.of(args[1]));
        for (long begun = System.nanoTime(); System.nanoTime() - begun < 2_000_000_000L;) {
            Document d = parse(small);
            for (var step : STEPS.values()) kept = step.apply(d);
        }
        kept = null;
        var parsed = repeat(() -> parse(page));
        Document d = parsed.answer();
        long nodes = d.nodeStream().count() - 1;
        show("parse", nodes, parsed.times());
        for (var step : STEPS.entrySet()) {
            var got = repeat(() -> step.getValue().apply(d));
            long size = got.answer().count();
            for (String text : got.answer().texts()) size += text.getBytes(StandardCharsets.UTF_8).length;
            show(step.getKey(), size, got.times());
        }
    }
}
