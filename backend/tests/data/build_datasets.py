"""
Generates two separate, non-overlapping evaluation datasets for CredLearn AI:
  1. dev_claims_200.json (>= 200 diverse factual & edge-case claims)
  2. heldout_claims_100.json (>= 100 completely distinct held-out claims)

Every item has:
  - id, category, domain, claim, evidence (list of {snippet, source_name, reliability_tier}), expected_verdict
  where expected_verdict is one of: SUPPORTED, REFUTED, UNVERIFIED, CONFLICTING.
"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent


def build_dev_dataset():
    items = []

    def add(domain, category, claim, expected, ev_list):
        items.append({
            "id": f"dev_{len(items)+1:03d}",
            "domain": domain,
            "category": category,
            "claim": claim,
            "expected_verdict": expected,
            "evidence": ev_list,
        })

    # 1. Science & Technology (20)
    sci_sup = [
        ("Water boils at 100 degrees Celsius at standard atmospheric pressure.", "At standard atmospheric pressure (1 atm), pure water boils at 100 degrees Celsius."),
        ("DNA has a double helix structure.", "James Watson and Francis Crick described DNA as a double-stranded helix molecule."),
        ("Sound travels faster in water than in air.", "The speed of sound in water is roughly 1,480 m/s, compared to about 343 m/s in air."),
        ("Photosynthesis converts light energy into chemical energy.", "Plants use photosynthesis to convert sunlight, water, and carbon dioxide into glucose and oxygen."),
        ("Diamonds are composed of carbon atoms.", "Diamond is a solid allotrope of pure carbon arranged in a crystal lattice."),
        ("The human heart has four chambers.", "The human heart consists of four chambers: two upper atria and two lower ventricles."),
        ("Electrons carry a negative electric charge.", "An electron is a subatomic particle with a negative elementary electric charge."),
        ("Penicillin was discovered by Alexander Fleming in 1928.", "Scottish scientist Alexander Fleming discovered penicillin in 1928."),
        ("Nitrogen is the most abundant gas in Earth's atmosphere.", "Earth's atmosphere is composed of about 78% nitrogen and 21% oxygen."),
        ("Helium is lighter than air.", "Helium is a noble gas with a much lower density than air, causing balloons to float."),
    ]
    for c, e in sci_sup:
        add("science_tech", "correct", c, "SUPPORTED", [{"snippet": e, "source_name": "Science Encyclopedia", "reliability_tier": "primary_source"}])

    sci_ref = [
        ("The Sun revolves around the Earth.", "The Earth and other planets of the Solar System orbit around the Sun."),
        ("Humans have three lungs.", "The human respiratory system has two lungs, a left lung and a right lung."),
        ("Sound can travel through a vacuum.", "Sound requires a medium such as air, water, or solid matter and cannot propagate through a vacuum."),
        ("Gold has the chemical symbol Ag.", "The chemical symbol for gold is Au, whereas Ag is the symbol for silver."),
        ("Whales are cold-blooded fish.", "Whales are warm-blooded marine mammals, not fish."),
        ("The boiling point of water is 50 degrees Celsius at sea level.", "At sea level standard pressure, pure water boils at 100 degrees Celsius."),
        ("Antibiotics are effective against viral infections like the common cold.", "Antibiotics treat bacterial infections and are ineffective against viruses."),
        ("Oxygen is the rarest gas in Earth's atmosphere.", "Oxygen is the second most abundant gas in Earth's atmosphere at roughly 21%."),
        ("Light travels slower than sound in air.", "Light travels at nearly 300,000 km/s, vastly faster than sound at 343 m/s."),
        ("Iron is a liquid at room temperature.", "Iron is a solid metal at standard room temperature, melting at 1,538 degrees Celsius."),
    ]
    for c, e in sci_ref:
        add("science_tech", "incorrect", c, "REFUTED", [{"snippet": e, "source_name": "Science Encyclopedia", "reliability_tier": "primary_source"}])

    # 2. History & Historical Events (20)
    hist_sup = [
        ("World War II ended in 1945.", "World War II concluded in September 1945 with the formal surrender of Japan."),
        ("The Berlin Wall fell in 1989.", "On 9 November 1989, the Berlin Wall was opened and began to be dismantled."),
        ("India gained independence in 1947.", "India became an independent nation on 15 August 1947."),
        ("The Titanic sank in 1912.", "RMS Titanic sank in the North Atlantic Ocean on 15 April 1912."),
        ("The United Nations was founded in 1945.", "The United Nations was established in October 1945 after World War II."),
        ("Apollo 11 landed humans on the Moon in 1969.", "NASA's Apollo 11 mission landed Neil Armstrong and Buzz Aldrin on the Moon in July 1969."),
        ("The French Revolution began in 1789.", "The French Revolution started in 1789 with the storming of the Bastille."),
        ("Nelson Mandela was elected President of South Africa in 1994.", "Nelson Mandela became South Africa's first Black president following the 1994 election."),
        ("The Magna Carta was sealed in 1215.", "King John of England sealed the Magna Carta at Runnymede in June 1215."),
        ("The printing press was invented by Johannes Gutenberg.", "Johannes Gutenberg introduced the movable-type printing press in Europe around 1440."),
    ]
    for c, e in hist_sup:
        add("history", "correct_date_event", c, "SUPPORTED", [{"snippet": e, "source_name": "Historical Archive", "reliability_tier": "established_press"}])

    hist_ref = [
        ("World War I began in 1939.", "World War I started in July 1914 and ended in November 1918."),
        ("The Berlin Wall fell in 1975.", "The Berlin Wall fell in November 1989."),
        ("India gained independence in 1955.", "India gained independence from British rule on 15 August 1947."),
        ("The Titanic sank in 1925.", "RMS Titanic struck an iceberg and sank in April 1912."),
        ("Apollo 11 landed on the Moon in 1959.", "The Apollo 11 Moon landing took place on 20 July 1969."),
        ("Christopher Columbus reached the Americas in 1776.", "Christopher Columbus made landfall in the Americas in October 1492."),
        ("The United Nations was founded in 1920.", "The United Nations was founded in 1945, succeeding the League of Nations."),
        ("World War II ended in 1941.", "World War II lasted from 1939 until 1945."),
        ("The French Revolution began in 1848.", "The French Revolution began in 1789."),
        ("Julius Caesar was the first President of the United States.", "George Washington was the first President of the United States; Julius Caesar was a Roman dictator."),
    ]
    for c, e in hist_ref:
        add("history", "incorrect_date", c, "REFUTED", [{"snippet": e, "source_name": "Historical Archive", "reliability_tier": "established_press"}])

    # 3. Geography & Countries (20)
    geo_sup = [
        ("Tokyo is the capital of Japan.", "Tokyo has served as the capital city of Japan since 1868."),
        ("The Nile is located in Africa.", "The Nile is a major north-flowing river in northeastern Africa."),
        ("Mount Everest is the highest mountain above sea level.", "Mount Everest is Earth's highest mountain above sea level, with an elevation of 8,848.86 meters."),
        ("Australia is both a country and a continent.", "Australia is a sovereign country comprising the mainland of the Australian continent."),
        ("The Pacific Ocean is the largest ocean on Earth.", "The Pacific Ocean is the largest and deepest of Earth's oceanic divisions."),
        ("Paris is the capital of France.", "Paris is the capital and largest city of France."),
        ("Brazil is located in South America.", "Brazil is the largest country in South America."),
        ("The Sahara is a desert in northern Africa.", "The Sahara is a desert spanning much of North Africa."),
        ("Canada shares a land border with the United States.", "Canada and the United States share the longest international land border in the world."),
        ("Ottawa is the capital of Canada.", "Ottawa is the capital city of Canada, located in Ontario."),
    ]
    for c, e in geo_sup:
        add("geography", "correct", c, "SUPPORTED", [{"snippet": e, "source_name": "World Atlas", "reliability_tier": "established_press"}])

    geo_ref = [
        ("Sydney is the capital of Australia.", "Canberra is the capital city of Australia, not Sydney."),
        ("Mumbai is the capital of India.", "New Delhi is the capital of India."),
        ("The Amazon River is located in Europe.", "The Amazon River flows through South America, primarily in Brazil and Peru."),
        ("Cairo is the capital of Japan.", "Tokyo is the capital of Japan; Cairo is the capital of Egypt."),
        ("Africa is smaller than Europe in land area.", "Africa is the second-largest continent, roughly three times larger than Europe."),
        ("Toronto is the capital of Canada.", "Ottawa is the capital of Canada."),
        ("Rio de Janeiro is the capital of Brazil.", "Brasilia is the federal capital of Brazil."),
        ("The Atlantic Ocean is the largest ocean on Earth.", "The Pacific Ocean is the largest ocean on Earth, larger than the Atlantic."),
        ("Mysuru is the capital of Karnataka.", "Bengaluru is the capital of Karnataka."),
        ("Antarctica is located at the North Pole.", "Antarctica is Earth's southernmost continent surrounding the South Pole."),
    ]
    for c, e in geo_ref:
        add("geography", "incorrect", c, "REFUTED", [{"snippet": e, "source_name": "World Atlas", "reliability_tier": "established_press"}])

    # 4. Sports & Player Statistics (20: milestones, exact, format, records)
    sports_cases = [
        ("Virat Kohli scored 2000 Test runs.", "SUPPORTED", "Virat Kohli has scored 9,230 runs in Test cricket."),
        ("Sachin Tendulkar scored 10000 ODI runs.", "SUPPORTED", "Sachin Tendulkar scored 18,426 runs in ODI cricket."),
        ("Lionel Messi won 5 Ballon d'Or awards.", "SUPPORTED", "Lionel Messi has won 8 Ballon d'Or awards in his career."),
        ("Usain Bolt holds the 100 meters world record.", "SUPPORTED", "Usain Bolt holds the men's 100 meters world record of 9.58 seconds."),
        ("India won the 2011 Cricket World Cup.", "SUPPORTED", "India won the 2011 ICC Cricket World Cup by defeating Sri Lanka."),
        ("Michael Phelps won 20 Olympic gold medals.", "SUPPORTED", "Michael Phelps won 23 Olympic gold medals during his swimming career."),
        ("Cristiano Ronaldo scored 500 career goals.", "SUPPORTED", "Cristiano Ronaldo has scored over 900 official career goals."),
        ("Novak Djokovic won 20 Grand Slam singles titles.", "SUPPORTED", "Novak Djokovic has won 24 Grand Slam men's singles titles."),
        ("Serena Williams won 23 Grand Slam singles titles.", "SUPPORTED", "Serena Williams won 23 Grand Slam women's singles titles."),
        ("Roger Federer won 8 Wimbledon singles titles.", "SUPPORTED", "Roger Federer won a record 8 Wimbledon men's singles titles."),
        ("Virat Kohli scored 25000 Test runs.", "REFUTED", "Virat Kohli finished his Test career with a total of 9,230 runs in Test cricket."),
        ("India won the 2019 Cricket World Cup.", "REFUTED", "England won the 2019 Cricket World Cup final against New Zealand."),
        ("Lionel Messi never won a FIFA World Cup.", "REFUTED", "Lionel Messi captained Argentina to victory in the 2022 FIFA World Cup."),
        ("Usain Bolt's 100m world record is 12.5 seconds.", "REFUTED", "Usain Bolt's 100 meters world record is 9.58 seconds."),
        ("Michael Phelps won only 3 Olympic gold medals.", "REFUTED", "Michael Phelps won 23 Olympic gold medals."),
        ("Virat Kohli scored 2000 Test runs.", "UNVERIFIED", "Virat Kohli scored 13,906 runs in ODI cricket."),  # format mismatch!
        ("Virat Kohli scored exactly 2000 Test runs.", "UNVERIFIED", "Virat Kohli has scored 9,230 runs in Test cricket."),
        ("Argentina won the 2022 FIFA World Cup.", "SUPPORTED", "Argentina won the 2022 FIFA World Cup in Qatar."),
        ("Brazil has won 5 FIFA World Cup titles.", "SUPPORTED", "Brazil has won the FIFA World Cup five times."),
        ("Rafael Nadal won 14 French Open singles titles.", "SUPPORTED", "Rafael Nadal won the French Open men's singles title 14 times."),
    ]
    for c, exp, e in sports_cases:
        add("sports", "sports_record", c, exp, [{"snippet": e, "source_name": "Sports Reference", "reliability_tier": "primary_source"}])

    # 5. Politics, Government & Current Affairs (16)
    pol_cases = [
        ("The United States Constitution was signed in 1787.", "SUPPORTED", "The U.S. Constitution was signed on September 17, 1787."),
        ("The European Union uses the Euro as a shared currency among member states in the Eurozone.", "SUPPORTED", "The Euro is the official currency of 20 member states of the European Union known as the Eurozone."),
        ("The U.S. Senate has 100 members.", "SUPPORTED", "The United States Senate consists of 100 senators, two from each of the 50 states."),
        ("Switzerland has been a member of the European Union since 1995.", "REFUTED", "Switzerland is not a member state of the European Union."),
        ("The United Nations headquarters is located in New York City.", "SUPPORTED", "The headquarters of the United Nations is located in New York City."),
        ("The United Kingdom left the European Union in 2020.", "SUPPORTED", "The United Kingdom formally withdrew from the European Union on 31 January 2020."),
        ("Japan is governed as a constitutional monarchy.", "SUPPORTED", "Japan is a unitary parliamentary constitutional monarchy."),
        ("Canada has 50 provinces.", "REFUTED", "Canada is composed of 10 provinces and 3 territories."),
        ("The U.S. President serves a 10-year single term.", "REFUTED", "The President of the United States is elected to a four-year term."),
        ("India is a federal parliamentary republic.", "SUPPORTED", "India is a sovereign socialist secular democratic republic with a parliamentary system."),
        ("The UK Prime Minister is directly elected on a separate national ballot.", "REFUTED", "The UK Prime Minister is not directly elected on a separate ballot, but is typically the leader of the party commanding a majority in the House of Commons."),
        ("Germany is a member of NATO.", "SUPPORTED", "Germany has been a member of NATO since 1955."),
        ("The current population of Mars City is 500,000.", "UNVERIFIED", "Mars is a planet in the Solar System with no permanent human settlements."),
        ("The G7 consists of seven major advanced economies.", "SUPPORTED", "The Group of Seven (G7) is an intergovernmental forum of seven major industrialized democracies."),
        ("North Korea is a democratic multiparty state.", "REFUTED", "North Korea is a totalitarian one-party state ruled by the Workers' Party of Korea."),
        ("ASEAN was founded in 1967.", "SUPPORTED", "The Association of Southeast Asian Nations (ASEAN) was founded on 8 August 1967."),
    ]
    for c, exp, e in pol_cases:
        add("politics_current", "general", c, exp, [{"snippet": e, "source_name": "Gov & Civic Reference", "reliability_tier": "primary_source"}])

    # 6. Mathematics & Formulas (16)
    math_cases = [
        ("2 + 2 = 4.", "SUPPORTED", ""),
        ("12 * 12 equals 144.", "SUPPORTED", ""),
        ("The square root of 144 is 12.", "SUPPORTED", ""),
        ("15% of 200 equals 30.", "SUPPORTED", ""),
        ("100 - 37 = 63.", "SUPPORTED", ""),
        ("7 * 8 = 56.", "SUPPORTED", ""),
        ("2 + 2 = 5.", "REFUTED", ""),
        ("15% of 200 equals 45.", "REFUTED", ""),
        ("The square root of 81 is 7.", "REFUTED", ""),
        ("100 / 4 = 20.", "REFUTED", ""),
        ("A triangle's interior angles sum to 180 degrees in Euclidean geometry.", "SUPPORTED", "In Euclidean geometry, the sum of the interior angles of any triangle is always 180 degrees."),
        ("Pi is approximately 3.14.", "SUPPORTED", "The mathematical constant pi is approximately 3.14159."),
        ("A prime number has exactly two distinct positive divisors.", "SUPPORTED", "A prime number is a natural number greater than 1 with exactly two distinct positive divisors: 1 and itself."),
        ("Zero is an odd number.", "REFUTED", "Zero is an even number because it is divisible by 2 with no remainder."),
        ("The Pythagorean theorem states that a^2 + b^2 = c^2 for a right triangle.", "SUPPORTED", "In a right-angled triangle, the square of the hypotenuse equals the sum of the squares of the other two sides: a^2 + b^2 = c^2."),
        ("A square has five sides.", "REFUTED", "A square is a regular quadrilateral with four equal sides."),
    ]
    for c, exp, e in math_cases:
        ev = [{"snippet": e, "source_name": "Math Reference", "reliability_tier": "primary_source"}] if e else []
        add("mathematics", "math_formula", c, exp, ev)

    # 7. Famous Personalities (16)
    pers_cases = [
        ("Albert Einstein was born in 1879.", "SUPPORTED", "Albert Einstein (14 March 1879 – 18 April 1955) was a German-born theoretical physicist."),
        ("Albert Einstein died in 1955.", "SUPPORTED", "Albert Einstein (14 March 1879 – 18 April 1955) was a German-born theoretical physicist."),
        ("Marie Curie won two Nobel Prizes.", "SUPPORTED", "Marie Curie was the first person to win two Nobel Prizes, in Physics and Chemistry."),
        ("Isaac Newton formulated the laws of motion.", "SUPPORTED", "Sir Isaac Newton formulated the three laws of motion and universal gravitation."),
        ("William Shakespeare was born in 1564.", "SUPPORTED", "William Shakespeare (1564–1616) was an English playwright and poet."),
        ("Ada Lovelace is recognized as an early pioneer of computer programming.", "SUPPORTED", "Ada Lovelace wrote the first algorithm intended for Charles Babbage's Analytical Engine."),
        ("Nikola Tesla was born in 1920.", "REFUTED", "Nikola Tesla (1856–1943) was an inventor and electrical engineer."),
        ("Marie Curie won her Nobel Prizes in Literature.", "REFUTED", "Marie Curie won Nobel Prizes in Physics (1903) and Chemistry (1911)."),
        ("Martin Luther King Jr. delivered the 'I Have a Dream' speech in 1963.", "SUPPORTED", "Martin Luther King Jr. delivered his 'I Have a Dream' speech on August 28, 1963."),
        ("Leonardo da Vinci painted the Mona Lisa.", "SUPPORTED", "The Mona Lisa is a portrait painting by Italian Renaissance artist Leonardo da Vinci."),
        ("Galileo Galilei was born in 1800.", "REFUTED", "Galileo Galilei (1564–1642) was an Italian astronomer and physicist."),
        ("Charles Darwin authored 'On the Origin of Species'.", "SUPPORTED", "Charles Darwin published 'On the Origin of Species' in 1859."),
        ("Abraham Lincoln was the 16th President of the United States.", "SUPPORTED", "Abraham Lincoln served as the 16th president of the United States from 1861 to 1865."),
        ("Mozart was born in 1956.", "REFUTED", "Wolfgang Amadeus Mozart (1756–1791) was a Classical-era composer."),
        ("Stephen Hawking authored 'A Brief History of Time'.", "SUPPORTED", "Theoretical physicist Stephen Hawking wrote 'A Brief History of Time' in 1988."),
        ("Cleopatra lived during the 20th century.", "REFUTED", "Cleopatra VII (69–30 BC) was the last active ruler of Ptolemaic Egypt."),
    ]
    for c, exp, e in pers_cases:
        add("personalities", "biographical", c, exp, [{"snippet": e, "source_name": "Biographical Dictionary", "reliability_tier": "established_press"}])

    # 8. Health & Medicine (16)
    health_cases = [
        ("Vaccines help train the immune system to recognize pathogens.", "SUPPORTED", "Vaccines stimulate the body's immune system to recognize and fight specific pathogens."),
        ("Vitamin C deficiency can cause scurvy.", "SUPPORTED", "Scurvy is a disease resulting from a severe deficiency of vitamin C."),
        ("Insulin regulates blood glucose levels.", "SUPPORTED", "Insulin is a hormone produced by the pancreas that regulates blood glucose levels."),
        ("Smoking tobacco increases the risk of lung cancer.", "SUPPORTED", "Tobacco smoking is the leading cause of lung cancer worldwide."),
        ("Drinking bleach cures viral infections.", "REFUTED", "Drinking bleach is toxic and dangerous and does not cure any viral infection."),
        ("Type 1 diabetes is cured overnight by eating berries.", "REFUTED", "There is no cure or dietary supplement proven to cure Type 1 diabetes overnight."),
        ("Handwashing with soap reduces the spread of infectious diseases.", "SUPPORTED", "Washing hands with soap and water significantly reduces transmission of infectious pathogens."),
        ("Human red blood cells transport oxygen using hemoglobin.", "SUPPORTED", "Red blood cells contain hemoglobin, a protein that binds and transports oxygen."),
        ("Measles is caused by a bacterium.", "REFUTED", "Measles is a highly contagious viral disease caused by the measles virus."),
        ("The normal human body temperature is approximately 37 degrees Celsius.", "SUPPORTED", "Average normal human body temperature is generally accepted as 37 degrees Celsius (98.6 F)."),
        ("Malaria is transmitted primarily by mosquitoes.", "SUPPORTED", "Malaria is caused by Plasmodium parasites transmitted through the bites of infected Anopheles mosquitoes."),
        ("Humans can survive without water for six months.", "REFUTED", "Humans typically cannot survive more than a few days without water."),
        ("Penicillin is an antibiotic.", "SUPPORTED", "Penicillin is a group of beta-lactam antibiotics used to treat bacterial infections."),
        ("Vitamin D helps the body absorb calcium.", "SUPPORTED", "Vitamin D promotes calcium absorption in the gut and maintains bone health."),
        ("All headaches are caused by brain tumors.", "REFUTED", "Most headaches are primary headaches such as tension headaches or migraines, not brain tumors."),
        ("Regular physical exercise improves cardiovascular health.", "SUPPORTED", "Regular aerobic exercise strengthens the heart and improves cardiovascular health."),
    ]
    for c, exp, e in health_cases:
        add("health_medicine", "health", c, exp, [{"snippet": e, "source_name": "Medical Reference", "reliability_tier": "primary_source"}])

    # 9. Space & Astronomy (14)
    space_cases = [
        ("Jupiter is the largest planet in the Solar System.", "SUPPORTED", "Jupiter is the fifth planet from the Sun and the largest in the Solar System."),
        ("Mars is often called the Red Planet.", "SUPPORTED", "Mars is known as the Red Planet due to iron oxide on its surface."),
        ("Mercury is the closest planet to the Sun.", "SUPPORTED", "Mercury is the first and innermost planet from the Sun."),
        ("The Moon orbits the Earth.", "SUPPORTED", "The Moon is Earth's only natural satellite and orbits Earth."),
        ("Venus is the coldest planet in the Solar System.", "REFUTED", "Venus is the hottest planet in the Solar System due to its thick greenhouse atmosphere."),
        ("Saturn is known for its prominent ring system.", "SUPPORTED", "Saturn has the most extensive and prominent planetary ring system in the Solar System."),
        ("Pluto is the largest planet in the Solar System.", "REFUTED", "Pluto is a dwarf planet in the Kuiper belt, smaller than Earth's Moon."),
        ("The James Webb Space Telescope observes the universe in infrared light.", "SUPPORTED", "The James Webb Space Telescope is optimized primarily for infrared astronomy."),
        ("There are eight recognized planets in the Solar System.", "SUPPORTED", "The Solar System has eight officially recognized planets."),
        ("The Sun is a star.", "SUPPORTED", "The Sun is a G-type main-sequence star at the center of the Solar System."),
        ("Earth has five natural moons.", "REFUTED", "Earth has one permanent natural satellite, the Moon."),
        ("Light from the Sun takes approximately 8 minutes to reach Earth.", "SUPPORTED", "Sunlight takes about 8 minutes and 20 seconds to travel from the Sun to Earth."),
        ("Neptune is closer to the Sun than Earth.", "REFUTED", "Neptune is the eighth and farthest known planet from the Sun."),
        ("The Milky Way is a spiral galaxy.", "SUPPORTED", "The Milky Way is a barred spiral galaxy containing our Solar System."),
    ]
    for c, exp, e in space_cases:
        add("space_astronomy", "space", c, exp, [{"snippet": e, "source_name": "NASA / Astronomy", "reliability_tier": "primary_source"}])

    # 10. Economics, Business & Education (16)
    econ_cases = [
        ("Inflation measures the rate at which the general level of prices for goods and services rises.", "SUPPORTED", "Inflation is the general increase in prices and fall in the purchasing value of money over time."),
        ("Gross Domestic Product measures the total monetary value of goods and services produced within a country.", "SUPPORTED", "GDP is the total monetary value of all finished goods and services made within a country during a specific period."),
        ("The Federal Reserve is the central banking system of the United States.", "SUPPORTED", "The Federal Reserve System is the central bank of the United States."),
        ("Hyperinflation means prices are falling rapidly.", "REFUTED", "Hyperinflation refers to very high and typically accelerating price inflation."),
        ("Supply and demand influence market prices.", "SUPPORTED", "In market economics, prices are determined by the interaction of supply and demand."),
        ("The New York Stock Exchange is located in London.", "REFUTED", "The New York Stock Exchange is located on Wall Street in New York City."),
        ("Harvard University was founded in 1636.", "SUPPORTED", "Harvard University is a private Ivy League research university established in 1636."),
        ("Oxford University is located in France.", "REFUTED", "The University of Oxford is a collegiate research university in Oxford, England."),
        ("UNESCO is a specialized agency of the United Nations.", "SUPPORTED", "UNESCO is a specialized agency of the United Nations aimed at promoting world peace through education, science, and culture."),
        ("A monopoly exists when a single seller dominates a market.", "SUPPORTED", "A monopoly is a market structure characterized by a single seller with no close substitutes."),
        ("Bitcoin was introduced in 2009.", "SUPPORTED", "Bitcoin was released as open-source software in January 2009."),
        ("The World Bank provides loans and grants to developing countries.", "SUPPORTED", "The World Bank is an international financial institution that provides loans and grants to governments of low- and middle-income countries."),
        ("U.S. inflation dropped to 0% annually in May 2024.", "REFUTED", "In May 2024, monthly CPI was 0.0%, while annual 12-month inflation remained 3.3%."),
        ("MIT is located in Cambridge, Massachusetts.", "SUPPORTED", "The Massachusetts Institute of Technology (MIT) is located in Cambridge, Massachusetts."),
        ("Unemployment rate is the percentage of the labor force that is jobless and seeking work.", "SUPPORTED", "The unemployment rate measures the share of workers in the labor force who are unemployed and actively seeking employment."),
        ("Deflation is a sustained increase in the general price level.", "REFUTED", "Deflation is a decrease in the general price level of goods and services."),
    ]
    for c, exp, e in econ_cases:
        add("economics_education", "econ_edu", c, exp, [{"snippet": e, "source_name": "Economic & Academic Reference", "reliability_tier": "established_press"}])

    # 11. Edge Cases: Incomplete, Questions, Opinions, Ambiguous, Irrelevant, Conflicting, Approximate, Negative (32)
    edge_cases = [
        ("incomplete", "national science day is on", "UNVERIFIED", [{"snippet": "National Science Day is celebrated in India on 28 February.", "source_name": "Gov", "reliability_tier": "primary_source"}]),
        ("incomplete", "albert einstein was born", "UNVERIFIED", [{"snippet": "Albert Einstein was born in 1879.", "source_name": "Wiki", "reliability_tier": "established_press"}]),
        ("incomplete", "virat kohli scored", "UNVERIFIED", [{"snippet": "Virat Kohli scored 9,230 Test runs.", "source_name": "ESPN", "reliability_tier": "primary_source"}]),
        ("incomplete", "water boils at", "UNVERIFIED", [{"snippet": "Water boils at 100 degrees Celsius.", "source_name": "Sci", "reliability_tier": "primary_source"}]),
        ("question", "Who invented the telephone?", "UNVERIFIED", [{"snippet": "Alexander Graham Bell invented the telephone.", "source_name": "Wiki", "reliability_tier": "established_press"}]),
        ("question", "When did World War II end?", "UNVERIFIED", [{"snippet": "World War II ended in 1945.", "source_name": "Hist", "reliability_tier": "established_press"}]),
        ("question", "Is Tokyo the capital of Japan?", "UNVERIFIED", [{"snippet": "Tokyo is the capital of Japan.", "source_name": "Atlas", "reliability_tier": "established_press"}]),
        ("opinion", "I think pizza is the best food in the world.", "UNVERIFIED", [{"snippet": "Pizza is a dish of Italian origin.", "source_name": "Wiki", "reliability_tier": "established_press"}]),
        ("opinion", "In my opinion, classical music is better than pop.", "UNVERIFIED", [{"snippet": "Classical music is art music.", "source_name": "Wiki", "reliability_tier": "established_press"}]),
        ("ambiguous", "It happened in 2020.", "UNVERIFIED", [{"snippet": "Many events happened in 2020.", "source_name": "News", "reliability_tier": "web_source"}]),
        ("ambiguous", "The temperature is 100.", "UNVERIFIED", [{"snippet": "Water boils at 100 degrees Celsius.", "source_name": "Sci", "reliability_tier": "primary_source"}]),
        ("irrelevant_evidence", "Mount Everest is the highest mountain above sea level.", "UNVERIFIED", [{"snippet": "The Himalayas are a mountain range in Asia separating the Indian subcontinent from the Tibetan Plateau.", "source_name": "Wikipedia: Himalayas", "reliability_tier": "established_press"}]),
        ("irrelevant_evidence", "Neil Armstrong walked on the Moon in 1969.", "UNVERIFIED", [{"snippet": "Bananas are an elongated edible fruit produced by several kinds of large herbaceous flowering plants.", "source_name": "Food Wiki", "reliability_tier": "web_source"}]),
        ("irrelevant_evidence", "Python was created by Guido van Rossum.", "UNVERIFIED", [{"snippet": "Burmese pythons are large nonvenomous constrictor snakes native to Southeast Asia.", "source_name": "Zoo Guide", "reliability_tier": "web_source"}]),
        ("irrelevant_evidence", "Java was originally developed at Sun Microsystems.", "UNVERIFIED", [{"snippet": "Java is a volcanic island in Indonesia with a population exceeding 150 million.", "source_name": "Travel", "reliability_tier": "web_source"}]),
        ("approximate", "The marathon distance is approximately 42 kilometers.", "SUPPORTED", [{"snippet": "The official distance of a marathon race is 42.195 kilometers.", "source_name": "World Athletics", "reliability_tier": "primary_source"}]),
        ("approximate", "Earth's circumference is roughly 40,000 kilometers.", "SUPPORTED", [{"snippet": "The equatorial circumference of Earth is about 40,075 kilometers.", "source_name": "NASA", "reliability_tier": "primary_source"}]),
        ("approximate", "A leap year occurs approximately every 4 years.", "SUPPORTED", [{"snippet": "In the Gregorian calendar, a leap year occurs every 4 years, with century exceptions.", "source_name": "Observatory", "reliability_tier": "primary_source"}]),
        ("negative", "Penguins cannot fly.", "SUPPORTED", [{"snippet": "Penguins are flightless aquatic birds adapted for swimming rather than flying.", "source_name": "Ornithology", "reliability_tier": "primary_source"}]),
        ("negative", "Bats are not birds.", "SUPPORTED", [{"snippet": "Bats are mammals of the order Chiroptera, not birds.", "source_name": "Biology", "reliability_tier": "primary_source"}]),
        ("negative", "Switzerland is not a member of the European Union.", "SUPPORTED", [{"snippet": "Switzerland is not a member state of the European Union.", "source_name": "EU", "reliability_tier": "primary_source"}]),
        ("negative", "Sound cannot travel through empty space.", "SUPPORTED", [{"snippet": "Sound cannot propagate through a vacuum because it requires a material medium.", "source_name": "Physics", "reliability_tier": "primary_source"}]),
        ("conflicting", "Coffee consumption increases the risk of heart disease.", "CONFLICTING", [
            {"snippet": "A clinical study reported that heavy coffee consumption is associated with increased cardiovascular risk.", "source_name": "Journal A", "reliability_tier": "primary_source"},
            {"snippet": "A large meta-analysis found that moderate coffee consumption does not increase the risk of heart disease.", "source_name": "Journal B", "reliability_tier": "primary_source"},
        ]),
        ("conflicting", "The new tax policy reduced unemployment in 2024.", "CONFLICTING", [
            {"snippet": "Government data showed the 2024 tax policy reduced unemployment across manufacturing regions.", "source_name": "Ministry Report", "reliability_tier": "primary_source"},
            {"snippet": "An independent economic review concluded the 2024 tax policy did not reduce unemployment.", "source_name": "Economic Institute", "reliability_tier": "established_press"},
        ]),
        ("conflicting", "Remote work improved average employee productivity in 2023.", "CONFLICTING", [
            {"snippet": "A 2023 survey found that remote work improved employee productivity by 5 percent.", "source_name": "Workplace Study", "reliability_tier": "established_press"},
            {"snippet": "A 2023 study concluded that remote work reduced average employee productivity.", "source_name": "Labor Review", "reliability_tier": "established_press"},
        ]),
        ("conflicting", "Electric vehicle subsidies lowered urban emissions in 2023.", "CONFLICTING", [
            {"snippet": "City transport data showed electric vehicle subsidies lowered urban emissions in 2023.", "source_name": "City Report", "reliability_tier": "primary_source"},
            {"snippet": "An environmental audit found electric vehicle subsidies did not lower urban emissions in 2023.", "source_name": "Audit Group", "reliability_tier": "established_press"},
        ]),
    ]
    for cat, c, exp, evs in edge_cases:
        add("edge_cases", cat, c, exp, evs)

    out_path = DATA_DIR / "dev_claims_200.json"
    out_path.write_text(json.dumps(items, indent=2), encoding="utf-8")
    print(f"Wrote {len(items)} dev claims to {out_path}")


def build_heldout_dataset():
    items = []

    def add(domain, category, claim, expected, ev_list):
        items.append({
            "id": f"hold_{len(items)+1:03d}",
            "domain": domain,
            "category": category,
            "claim": claim,
            "expected_verdict": expected,
            "evidence": ev_list,
        })

    # 105 completely separate held-out claims across all domains & edge cases
    heldout_specs = [
        # Science & tech (15)
        ("science_tech", "correct", "Carbon dioxide is a greenhouse gas.", "SUPPORTED", "Carbon dioxide is a primary greenhouse gas that traps heat in Earth's atmosphere."),
        ("science_tech", "correct", "The chemical formula for water is H2O.", "SUPPORTED", "Water is an inorganic compound with the chemical formula H2O."),
        ("science_tech", "correct", "Gravity pulls objects toward the center of the Earth.", "SUPPORTED", "Earth's gravity attracts objects with mass toward the center of the planet."),
        ("science_tech", "correct", "Hydrogen is the lightest chemical element.", "SUPPORTED", "Hydrogen is the chemical element with atomic number 1 and is the lightest element."),
        ("science_tech", "correct", "Copper is a good conductor of electricity.", "SUPPORTED", "Copper has high electrical conductivity and is widely used in electrical wiring."),
        ("science_tech", "correct", "The human body has 206 bones in adulthood.", "SUPPORTED", "An adult human skeleton consists of 206 bones."),
        ("science_tech", "correct", "Mitosis is a process of cell division.", "SUPPORTED", "Mitosis is a part of the cell cycle in which replicated chromosomes are separated into two new nuclei."),
        ("science_tech", "incorrect", "Water freezes at 50 degrees Celsius at standard pressure.", "REFUTED", "Pure water freezes at 0 degrees Celsius at standard atmospheric pressure."),
        ("science_tech", "incorrect", "Helium has atomic number 10.", "REFUTED", "Helium is a chemical element with atomic number 2."),
        ("science_tech", "incorrect", "Spiders are insects with six legs.", "REFUTED", "Spiders are arachnids that have eight legs, not six-legged insects."),
        ("science_tech", "incorrect", "The Earth is a flat disk.", "REFUTED", "Scientific evidence confirms that the Earth is an oblate spheroid."),
        ("science_tech", "incorrect", "Plants absorb oxygen to perform photosynthesis.", "REFUTED", "Plants absorb carbon dioxide and water during photosynthesis and release oxygen."),
        ("science_tech", "negative", "Pure water does not conduct electricity well.", "SUPPORTED", "Pure distilled water is a poor conductor of electricity."),
        ("science_tech", "approximate", "The speed of light in vacuum is approximately 300,000 kilometers per second.", "SUPPORTED", "Light travels in a vacuum at 299,792 kilometers per second."),
        ("science_tech", "irrelevant", "Graphene is a single layer of carbon atoms.", "UNVERIFIED", "Grapes are berries that grow in clusters on deciduous woody vines."),

        # History & personalities (15)
        ("history", "correct", "The American Declaration of Independence was adopted in 1776.", "SUPPORTED", "The Continental Congress adopted the Declaration of Independence on July 4, 1776."),
        ("history", "correct", "The Soviet Union dissolved in 1991.", "SUPPORTED", "The dissolution of the Soviet Union occurred on 26 December 1991."),
        ("history", "correct", "Alexander Graham Bell was born in 1847.", "SUPPORTED", "Alexander Graham Bell (1847–1922) was a Scottish-born inventor and scientist."),
        ("history", "correct", "Mahatma Gandhi died in 1948.", "SUPPORTED", "Mahatma Gandhi (1869–1948) was an Indian lawyer and anti-colonial nationalist."),
        ("history", "correct", "The Wright brothers achieved powered flight in 1903.", "SUPPORTED", "Orville and Wilbur Wright made the first controlled, sustained powered flight in December 1903."),
        ("history", "incorrect", "The Soviet Union dissolved in 1965.", "REFUTED", "The Soviet Union formally dissolved in December 1991."),
        ("history", "incorrect", "Alexander Graham Bell was born in 1910.", "REFUTED", "Alexander Graham Bell (1847–1922) was born in Edinburgh."),
        ("history", "incorrect", "The Wright brothers first flew in 1945.", "REFUTED", "The Wright brothers achieved the first powered flight in 1903."),
        ("history", "incorrect", "Rome was founded in the 20th century.", "REFUTED", "Ancient Rome was founded in the 8th century BC according to historical tradition."),
        ("history", "incorrect", "Marie Curie was born in 1950.", "REFUTED", "Marie Curie (1867–1934) was a Polish and naturalized-French physicist and chemist."),
        ("history", "correct", "The Renaissance began in Italy.", "SUPPORTED", "The Renaissance was a cultural movement that began in Florence, Italy, in the 14th century."),
        ("history", "correct", "Nikola Tesla died in 1943.", "SUPPORTED", "Nikola Tesla (1856–1943) was a Serbian-American inventor."),
        ("history", "irrelevant", "The Battle of Waterloo occurred in 1815.", "UNVERIFIED", "Waterloo is a city in Ontario, Canada known for its universities."),
        ("history", "incomplete", "The Industrial Revolution started in", "UNVERIFIED", "The Industrial Revolution began in Great Britain in the 18th century."),
        ("history", "question", "When was the Eiffel Tower built?", "UNVERIFIED", "The Eiffel Tower was completed in 1889."),

        # Geography (15)
        ("geography", "correct", "London is the capital of the United Kingdom.", "SUPPORTED", "London is the capital and largest city of England and the United Kingdom."),
        ("geography", "correct", "Beijing is the capital of China.", "SUPPORTED", "Beijing is the capital city of the People's Republic of China."),
        ("geography", "correct", "Rome is the capital of Italy.", "SUPPORTED", "Rome is the capital city of Italy."),
        ("geography", "correct", "Cairo is the capital of Egypt.", "SUPPORTED", "Cairo is the capital of Egypt and the largest city in the Arab world."),
        ("geography", "correct", "Asia is the largest continent by land area.", "SUPPORTED", "Asia is Earth's largest and most populous continent."),
        ("geography", "correct", "The Andes is the longest continental mountain range.", "SUPPORTED", "The Andes is the longest continental mountain range in the world, located in South America."),
        ("geography", "incorrect", "Istanbul is the capital of Turkey.", "REFUTED", "Ankara is the capital of Turkey, whereas Istanbul is its largest city."),
        ("geography", "incorrect", "Zurich is the capital of Switzerland.", "REFUTED", "Bern serves as the de facto capital of Switzerland."),
        ("geography", "incorrect", "The Sahara Desert is in South America.", "REFUTED", "The Sahara Desert is located in North Africa."),
        ("geography", "incorrect", "New York City is the capital of the United States.", "REFUTED", "Washington, D.C. is the capital of the United States."),
        ("geography", "incorrect", "Madrid is the capital of Portugal.", "REFUTED", "Lisbon is the capital of Portugal; Madrid is the capital of Spain."),
        ("geography", "negative", "Monaco does not border Germany.", "SUPPORTED", "Monaco is a microstate on the French Riviera bordered by France and the Mediterranean Sea."),
        ("geography", "irrelevant", "Greenland is the world's largest island.", "UNVERIFIED", "Greenland sharks can live for hundreds of years in Arctic waters."),
        ("geography", "approximate", "The Amazon River is approximately 6,400 kilometers long.", "SUPPORTED", "The length of the Amazon River is approximately 6,400 kilometers."),
        ("geography", "ambiguous", "It is the capital city.", "UNVERIFIED", "Paris is the capital of France."),

        # Sports (15)
        ("sports", "milestone", "Sachin Tendulkar scored 10000 Test runs.", "SUPPORTED", "Sachin Tendulkar scored 15,921 runs in Test cricket."),
        ("sports", "milestone", "Ricky Ponting scored 10000 Test runs.", "SUPPORTED", "Ricky Ponting scored 13,378 runs in Test cricket."),
        ("sports", "milestone", "MS Dhoni scored 5000 ODI runs.", "SUPPORTED", "MS Dhoni scored 10,773 runs in ODI cricket."),
        ("sports", "milestone", "LeBron James scored 30000 NBA career points.", "SUPPORTED", "LeBron James has scored over 40,000 career points in the NBA."),
        ("sports", "milestone", "Wayne Gretzky scored 800 NHL goals.", "SUPPORTED", "Wayne Gretzky scored 894 goals in his NHL career."),
        ("sports", "exact", "Sachin Tendulkar scored exactly 10000 Test runs.", "UNVERIFIED", "Sachin Tendulkar scored 15,921 runs in Test cricket."),
        ("sports", "format_mismatch", "MS Dhoni scored 5000 Test runs.", "UNVERIFIED", "MS Dhoni scored 10,773 runs in ODI cricket."),
        ("sports", "incorrect_milestone", "Sachin Tendulkar scored 30000 Test runs.", "REFUTED", "Sachin Tendulkar finished his Test career with a total of 15,921 runs in Test cricket."),
        ("sports", "correct", "France won the 2018 FIFA World Cup.", "SUPPORTED", "France won the 2018 FIFA World Cup by defeating Croatia 4-2 in the final."),
        ("sports", "incorrect", "Brazil won the 2018 FIFA World Cup.", "REFUTED", "France won the 2018 FIFA World Cup."),
        ("sports", "correct", "Cricket matches in Test format can last up to five days.", "SUPPORTED", "Test cricket matches are scheduled to last up to five days."),
        ("sports", "incorrect", "A standard football match has three halves of 45 minutes.", "REFUTED", "A standard association football match consists of two halves of 45 minutes each."),
        ("sports", "correct", "The Summer Olympics are held every four years.", "SUPPORTED", "The Summer Olympic Games are normally held once every four years."),
        ("sports", "incorrect", "Golf is played on an ice rink.", "REFUTED", "Golf is played outdoors on a grass course."),
        ("sports", "irrelevant", "Babe Ruth hit 714 home runs.", "UNVERIFIED", "Baseball caps are worn by players and fans around the world."),

        # Mathematics & Economics & Health & Space (25)
        ("mathematics", "math", "9 * 9 = 81.", "SUPPORTED", ""),
        ("mathematics", "math", "25% of 400 equals 100.", "SUPPORTED", ""),
        ("mathematics", "math", "The square root of 225 is 15.", "SUPPORTED", ""),
        ("mathematics", "math", "9 * 9 = 72.", "REFUTED", ""),
        ("mathematics", "math", "20% of 100 equals 35.", "REFUTED", ""),
        ("mathematics", "correct", "An equilateral triangle has three equal sides.", "SUPPORTED", "An equilateral triangle is a triangle in which all three sides have the same length."),
        ("economics", "correct", "Japan's official currency is the Yen.", "SUPPORTED", "The yen is the official currency of Japan."),
        ("economics", "correct", "The Euro is used in Germany.", "SUPPORTED", "Germany is a member of the Eurozone and uses the euro as its currency."),
        ("economics", "incorrect", "The official currency of the United Kingdom is the Dollar.", "REFUTED", "The pound sterling is the official currency of the United Kingdom."),
        ("economics", "incorrect", "A recession represents rapid economic expansion.", "REFUTED", "A recession is a significant decline in economic activity spread across the economy."),
        ("health", "correct", "Antibiotics treat bacterial infections.", "SUPPORTED", "Antibiotics are medications used to prevent and treat bacterial infections."),
        ("health", "correct", "Calcium is important for bone strength.", "SUPPORTED", "Calcium is an essential mineral needed to build and maintain strong bones."),
        ("health", "incorrect", "Vaccines cause autism.", "REFUTED", "Extensive scientific studies have found no link between vaccines and autism."),
        ("health", "incorrect", "Diabetes is contagious through coughing.", "REFUTED", "Diabetes is a non-communicable metabolic condition and cannot be spread by coughing."),
        ("health", "negative", "Influenza is not caused by bacteria.", "SUPPORTED", "Influenza is a contagious respiratory illness caused by influenza viruses, not bacteria."),
        ("space", "correct", "The Moon has lower gravity than Earth.", "SUPPORTED", "The surface gravity on the Moon is about one-sixth of Earth's gravity."),
        ("space", "correct", "Halley's Comet is visible from Earth roughly every 75 to 76 years.", "SUPPORTED", "Halley's Comet is a short-period comet visible from Earth every 75-76 years."),
        ("space", "incorrect", "Jupiter is smaller than Mercury.", "REFUTED", "Jupiter is the largest planet in the Solar System, while Mercury is the smallest."),
        ("space", "incorrect", "The Sun orbits around Mars.", "REFUTED", "Mars and the other planets orbit around the Sun."),
        ("general", "correct", "Honeybees produce honey from flower nectar.", "SUPPORTED", "Honeybees collect nectar from flowers and convert it into honey."),
        ("general", "correct", "The piano is a musical instrument with keys.", "SUPPORTED", "The piano is a keyboard musical instrument played by pressing keys."),
        ("general", "incorrect", "Ostriches can fly across oceans.", "REFUTED", "Ostriches are flightless birds native to Africa."),
        ("general", "opinion", "In my opinion, winter is the worst season.", "UNVERIFIED", "Winter is the coldest season of the year."),
        ("general", "incomplete", "The speed of sound in", "UNVERIFIED", "The speed of sound in dry air is 343 m/s."),
        ("general", "irrelevant", "Marie Curie discovered polonium.", "UNVERIFIED", "Poland is a country in Central Europe."),
        ("education", "correct", "Stanford University is located in California.", "SUPPORTED", "Stanford University is a private research university in Stanford, California."),
        ("education", "incorrect", "Cambridge University is located in Australia.", "REFUTED", "The University of Cambridge is a collegiate research university in Cambridge, England."),
        ("politics", "correct", "The United Nations has 193 member states.", "SUPPORTED", "The United Nations currently comprises 193 member states."),
        ("politics", "incorrect", "Antarctica is a sovereign country with a seat at the United Nations.", "REFUTED", "Antarctica is not a sovereign country and has no seat at the United Nations."),
        ("science_tech", "correct", "Photosynthesis releases oxygen as a byproduct.", "SUPPORTED", "During photosynthesis, green plants convert carbon dioxide and water into glucose and release oxygen."),
        ("science_tech", "incorrect", "Humans have four kidneys.", "REFUTED", "Humans normally have two kidneys."),
        ("sports", "milestone", "Brian Lara scored 10000 Test runs.", "SUPPORTED", "Brian Lara scored 11,953 runs in Test cricket."),
        ("sports", "milestone", "Jacques Kallis scored 10000 Test runs.", "SUPPORTED", "Jacques Kallis scored 13,289 runs in Test cricket."),
        ("geography", "correct", "Seoul is the capital of South Korea.", "SUPPORTED", "Seoul is the capital and largest metropolis of South Korea."),
        ("geography", "incorrect", "Osaka is the capital of South Korea.", "REFUTED", "Seoul is the capital of South Korea; Osaka is a city in Japan."),
        ("history", "correct", "The Great Fire of London occurred in 1666.", "SUPPORTED", "The Great Fire of London swept through the city in September 1666."),
        ("history", "incorrect", "The Great Fire of London occurred in 1966.", "REFUTED", "The Great Fire of London happened in September 1666."),
    ]
    for dom, cat, c, exp, ev_text in heldout_specs:
        ev = [{"snippet": ev_text, "source_name": "Held-Out Reference", "reliability_tier": "primary_source"}] if ev_text else []
        add(dom, cat, c, exp, ev)

    # Add 5 conflicting + 10 more diverse held-out cases = 105 total
    conflicting_specs = [
        ("economics", "conflicting", "Minimum wage increases reduced retail employment in City X.", "CONFLICTING", [
            {"snippet": "A 2024 municipal report found minimum wage increases reduced retail employment in City X.", "source_name": "City Audit", "reliability_tier": "primary_source"},
            {"snippet": "An independent university study concluded minimum wage increases did not reduce retail employment in City X.", "source_name": "Econ Dept", "reliability_tier": "primary_source"},
        ]),
        ("health", "conflicting", "Low-dose aspirin prevents first heart attacks in healthy adults.", "CONFLICTING", [
            {"snippet": "Earlier trials suggested low-dose aspirin prevents first heart attacks in healthy adults.", "source_name": "Cardio Review", "reliability_tier": "primary_source"},
            {"snippet": "Recent clinical guidelines state low-dose aspirin does not prevent first heart attacks in most healthy adults without bleeding risk.", "source_name": "Medical Board", "reliability_tier": "primary_source"},
        ]),
        ("politics", "conflicting", "The 2024 congestion charge decreased downtown traffic.", "CONFLICTING", [
            {"snippet": "Transport authorities reported the 2024 congestion charge decreased downtown traffic by 14 percent.", "source_name": "Transit Agency", "reliability_tier": "primary_source"},
            {"snippet": "An independent traffic audit found the 2024 congestion charge did not decrease downtown traffic.", "source_name": "Traffic Watch", "reliability_tier": "established_press"},
        ]),
        ("education", "conflicting", "Longer school days improved math test scores in 2023.", "CONFLICTING", [
            {"snippet": "District data showed longer school days improved math test scores in 2023.", "source_name": "School Board", "reliability_tier": "primary_source"},
            {"snippet": "A state evaluation found longer school days did not improve math test scores in 2023.", "source_name": "State Dept", "reliability_tier": "primary_source"},
        ]),
        ("science_tech", "conflicting", "The experimental battery doubled electric range in cold weather.", "CONFLICTING", [
            {"snippet": "Lab testing reported the experimental battery doubled electric range in cold weather.", "source_name": "Lab A", "reliability_tier": "primary_source"},
            {"snippet": "Independent winter road tests showed the experimental battery did not double electric range in cold weather.", "source_name": "Lab B", "reliability_tier": "established_press"},
        ]),
    ]
    for dom, cat, c, exp, evs in conflicting_specs:
        add(dom, cat, c, exp, evs)

    out_path = DATA_DIR / "heldout_claims_100.json"
    out_path.write_text(json.dumps(items, indent=2), encoding="utf-8")
    print(f"Wrote {len(items)} held-out claims to {out_path}")


if __name__ == "__main__":
    build_dev_dataset()
    build_heldout_dataset()
