-- Boucle de generation autonome. Recoit un prompt token par token ; au dernier (p_last), genere jusqu'a <end>.
-- <SW_READ> : la carte insere <nX> pour chaque interrupteur leve puis <SW_END>, et la generation reprend.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity agent is
  generic (MAXGEN : positive := 400);
  port (clk : in std_logic; sw : in std_logic_vector(15 downto 0);
        p_tok : in unsigned(8 downto 0); p_valid, p_clear, p_last, p_auto, p_greedy, p_smart, abort : in std_logic; p_ready : out std_logic;  -- p_last sans p_auto : un seul token ; p_smart : deterministe si la reponse commence par une action, sinon hasard
        c_clear, c_greedy, c_sample, c_valid : out std_logic; c_tok : out unsigned(8 downto 0); c_ready : in std_logic;       -- vers karl_core
        g_tok : in unsigned(8 downto 0); g_valid : in std_logic;
        o_tok : out unsigned(8 downto 0); o_valid, o_gen, o_done : out std_logic);      -- tokens produits (o_gen = 1) ou accuse de reception (0)
end entity;
architecture rtl of agent is
  type st_t is (A_IDLE, A_CLR, A_CLR1, A_FEED, A_SENT, A_RUN, A_NEXT, A_SW);
  signal st : st_t := A_IDLE; signal t, got : unsigned(8 downto 0) := (others => '0'); signal smp, auto, greedy, inj, smart, stopreq : std_logic := '0';
  signal n : natural range 0 to MAXGEN := 0; signal i : natural range 0 to 16 := 0; signal s1, s2, snap : std_logic_vector(15 downto 0) := (others => '0');
begin
  p_ready <= '1' when st = A_IDLE else '0'; c_tok <= t; c_sample <= smp; c_greedy <= greedy; c_valid <= '1' when st = A_FEED else '0';
  process (clk) begin if rising_edge(clk) then
    s1 <= sw; s2 <= s1; c_clear <= '0'; o_valid <= '0'; o_done <= '0'; if abort = '1' then stopreq <= '1'; end if;
    case st is
      when A_IDLE =>
        if p_valid = '1' then t <= p_tok; smp <= p_last; auto <= p_auto and p_last; greedy <= p_greedy or p_smart; smart <= p_smart; stopreq <= '0'; inj <= '0'; n <= 0; if p_clear = '1' then st <= A_CLR; else st <= A_FEED; end if; end if;
      when A_CLR => if c_ready = '1' then c_clear <= '1'; st <= A_CLR1; end if;
      when A_CLR1 => if c_clear = '0' then st <= A_FEED; end if;
      when A_FEED => if c_ready = '1' then st <= A_SENT; end if;
      when A_SENT => st <= A_RUN;
      when A_RUN =>
        if g_valid = '1' then got <= g_tok; end if;
        if c_ready = '1' then st <= A_NEXT; end if;
      when A_NEXT =>
        st <= A_IDLE;
        if inj = '1' then st <= A_SW;
        else
          o_valid <= '1'; o_gen <= smp; o_tok <= got;
          if auto = '1' and got /= 0 and n /= MAXGEN and stopreq = '0' then
            if smart = '1' and n = 0 and (got < 3 or got > 46) then greedy <= '0'; end if;
            n <= n + 1; t <= got; st <= A_FEED;
            if got = 39 then smp <= '0'; inj <= '1'; i <= 0; snap <= s2; end if;
          elsif smp = '1' then o_done <= '1'; end if;
        end if;
      when A_SW =>                                               -- une case par cycle jusqu'au prochain interrupteur leve
        if i = 16 then t <= to_unsigned(40, 9); smp <= '1'; inj <= '0'; st <= A_FEED; o_valid <= '1'; o_gen <= '1'; o_tok <= to_unsigned(40, 9);
        else
          i <= i + 1;
          if snap(i) = '1' then t <= to_unsigned(7 + i, 9); st <= A_FEED; o_valid <= '1'; o_gen <= '1'; o_tok <= to_unsigned(7 + i, 9); end if;
        end if;
    end case;
  end if; end process;
end architecture;
