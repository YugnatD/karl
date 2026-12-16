-- Deux produits matrice-vecteur (704x256 puis 256x704) avec la flash comme poids ; UART : "<crc32 des y> <clk>".
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use work.util_pkg.all;
entity mvtest is
  generic (ADDR0 : natural := 1261568; BAUD_DIV : positive := 868);
  port (clk : in std_logic; uart_tx : out std_logic; led : out std_logic_vector(15 downto 0);
        qspi_cs_n : out std_logic; qspi_dq : inout std_logic_vector(3 downto 0));
end entity;
architecture rtl of mvtest is
  type st_t is (S_WAIT, S_START, S_RUN, S_SEND);
  signal st : st_t := S_WAIT;
  signal w : unsigned(9 downto 0) := (others => '0');
  signal sel, go, stop, busy, sv, sr, yv, tr, seen : std_logic := '0';
  signal tv : std_logic := '0';
  signal sd, td : std_logic_vector(7 downto 0) := (others => '0');
  signal groups : unsigned(4 downto 0); signal rows, xa : unsigned(9 downto 0);
  signal xd : signed(7 downto 0) := (others => '0');
  signal yd : signed(31 downto 0); signal ysh, crc : std_logic_vector(31 downto 0) := (others => '0');
  signal nb : natural range 0 to 4 := 0; signal i : natural range 0 to 19 := 0;
  signal t : unsigned(31 downto 0) := (others => '0'); signal msg : std_logic_vector(67 downto 0) := (others => '0');
  type rom_t is array (0 to 1023) of signed(7 downto 0);
  function init return rom_t is variable r : rom_t; variable s : unsigned(15 downto 0) := x"1234"; begin
    for k in r'range loop r(k) := signed(s(15 downto 8)); s := resize(s * 25173, 16) + 13849; end loop; return r; end function;
  constant ROM : rom_t := init;
begin
  groups <= to_unsigned(8, 5) when sel = '0' else to_unsigned(22, 5);
  rows <= to_unsigned(704, 10) when sel = '0' else to_unsigned(256, 10);
  u_q : entity work.qspi_stream port map (clk => clk, phase => "011", start => go, stop => stop, addr => to_unsigned(ADDR0, 24),
    m_data => sd, m_valid => sv, m_ready => sr, cs_n => qspi_cs_n, dq => qspi_dq);
  u_m : entity work.matvec port map (clk => clk, start => go, groups => groups, rows => rows, busy => busy, s_data => sd, s_valid => sv, s_ready => sr,
    x_addr => xa, x_data => resize(xd, 12), y_data => yd, y_valid => yv);
  u_t : entity work.uart_tx generic map (DIV => BAUD_DIV) port map (clk => clk, data => td, valid => tv, ready => tr, tx => uart_tx);
  led <= crc(15 downto 0);
  process (clk) begin if rising_edge(clk) then
    go <= '0'; stop <= '0'; tv <= '0'; xd <= ROM(to_integer(xa));
    if yv = '1' then ysh <= std_logic_vector(yd); nb <= 4;
    elsif nb /= 0 then crc <= crc32_byte(crc, ysh(7 downto 0)); ysh <= x"00" & ysh(31 downto 8); nb <= nb - 1; end if;
    case st is
      when S_WAIT => w <= w + 1; if w = 1023 then st <= S_START; end if;
      when S_START => go <= '1'; crc <= (others => '1'); t <= (others => '0'); seen <= '0'; i <= 0; st <= S_RUN;
      when S_RUN => t <= t + 1; if busy = '1' then seen <= '1'; end if;
        if seen = '1' and busy = '0' and nb = 0 and yv = '0' then w <= w + 1; if w = 7 then stop <= '1'; st <= S_SEND; end if; else w <= (others => '0'); end if;
      when S_SEND =>
        seen <= '0';
        if i = 0 then msg <= (not crc) & x"0" & std_logic_vector(t); i <= 1;
        elsif tr = '1' and tv = '0' then
          tv <= '1'; i <= i + 1; td <= hex(msg(67 downto 64)); msg <= msg(63 downto 0) & x"0";
          if i = 9 then td <= x"20"; end if;
          if i = 18 then td <= x"0A"; i <= 0; sel <= not sel; w <= (others => '0'); st <= S_WAIT; end if;
        end if;
    end case;
  end if; end process;
end architecture;
